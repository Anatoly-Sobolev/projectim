-- Контрольная фикстура. Идентификаторы, сроки и решения вымышлены.
-- Выполнять после schema.sql в одноразовой БД с ON_ERROR_STOP=1.
SET search_path=pilot,public;
BEGIN;
SET LOCAL search_path = pilot, pg_temp;
SET LOCAL plpgsql.check_asserts = on;
SET LOCAL TIME ZONE 'Asia/Omsk';
INSERT INTO organization VALUES (1,'Центр','center',true),(2,'Вуз','university',false),
    (3,'Компания','company',false),(4,'Другой центр','center',false);
INSERT INTO department VALUES (1,2,'Кафедра 1'),(2,2,'Кафедра 2');
INSERT INTO policy VALUES (1,1,1,'2027-05-25 16:00','Лист А',true),
    (2,2,1,'2027-05-27 12:00','Лист Б',false),
    (3,1,2,'2026-12-18 17:00','Архив',false);
INSERT INTO cohort VALUES
    (1,2,1,1,'А','2027-1'),(2,2,2,2,'Б','2027-1'),(3,2,2,2,'В','2027-1'),
    (4,2,2,2,'Г','2027-1'),(5,2,1,3,'Д','2026-2');
INSERT INTO coordinator_scope VALUES ('coord',1,1),('coord',1,2),('restricted',1,2),('other',4,1);
INSERT INTO project
    SELECT i,1,3,'П'||lpad(i::text,2,'0'),'2027-1',1,'Тестовый кейс','active'
    FROM generate_series(1,11) i;
INSERT INTO student SELECT i,2,'С'||lpad(i::text,2,'0') FROM generate_series(1,39) i;
-- Матрица из module-b/checks.py. Количество людей по реестру не оценивается.
CREATE TEMP TABLE fixture AS
WITH matrix(p,a,b,c,d) AS (VALUES
 (1,4,1,2,0),(2,5,0,1,0),(3,4,1,0,0),(4,0,2,1,1),(5,3,0,0,0),
 (6,2,1,0,0),(7,2,0,1,0),(8,2,0,1,0),(9,2,0,0,0),(10,2,0,0,0),(11,1,0,0,0))
SELECT row_number() OVER (ORDER BY p,g,i)::int AS id,p,g
FROM matrix,generate_series(1,4) g,generate_series(1,(ARRAY[a,b,c,d])[g]) i;
INSERT INTO participation
    SELECT id,id,2,g,p,'2027-1','Разработчик','Отбор',true FROM fixture;
INSERT INTO participation
    SELECT id+100,id,2,g,p,'2027-1','Разработчик','Отбор',true FROM fixture
    ON CONFLICT(project_id,student_id) DO NOTHING;
INSERT INTO practice VALUES (4,'Наставник','2027-05-01','2027-05-28','Договор 1');
INSERT INTO event(project_id,id,current_rev) SELECT id,1,1 FROM project;
INSERT INTO event_version(project_id,event_id,rev,starts_at,reason,actor)
    SELECT id,1,1,'2027-05-17 10:00','Начало','coord' FROM project;
SET CONSTRAINTS ALL IMMEDIATE;
DO $$
BEGIN
    ASSERT (SELECT count(*) FROM participation)=39;
    ASSERT (SELECT array_agg(n ORDER BY cohort_id) FROM
        (SELECT cohort_id,count(*)::int n FROM participation GROUP BY cohort_id) t)=ARRAY[27,5,6,1];
    BEGIN
        PERFORM move_defense(1,1,1,'2027-05-18 14:30','Проверка прав','restricted');
        RAISE EXCEPTION 'No scope check';
    EXCEPTION WHEN SQLSTATE 'P1002' THEN NULL; END;
    ASSERT move_defense(1,1,1,'2027-05-18 14:30','Новый слот','coord')=7;
    ASSERT (SELECT count(*) FROM participation a JOIN event e ON e.project_id=a.project_id
        WHERE e.current_rev=1)=32;
    ASSERT (SELECT array_agg(n ORDER BY cohort_id) FROM
        (SELECT cohort_id,count(*)::int n FROM participation a JOIN notice o
          ON o.participation_id=a.id GROUP BY cohort_id) t)=ARRAY[4,1,2];
    BEGIN
        INSERT INTO notice(project_id,event_id,rev,participation_id,channel)
            VALUES(1,1,2,8,'messenger');
        RAISE EXCEPTION 'Another team in outbox';
    EXCEPTION WHEN foreign_key_violation THEN NULL; END;
    BEGIN
        INSERT INTO notice SELECT * FROM notice LIMIT 1;
        RAISE EXCEPTION 'Duplicate';
    EXCEPTION WHEN unique_violation THEN NULL; END;
    BEGIN
        PERFORM move_defense(1,1,1,'2027-05-18 14:30','Устаревший запрос','coord');
        RAISE EXCEPTION 'Stale write';
    EXCEPTION WHEN SQLSTATE 'P1001' THEN NULL; END;
    ASSERT (SELECT count(*) FROM notice)=7;
END $$;
UPDATE notice SET status='accepted',attempts=1,receipt='ok' WHERE participation_id<>7;
UPDATE notice SET status='retry',attempts=1 WHERE participation_id=7;
SELECT rev,status,count(*) AS records FROM notice GROUP BY rev,status ORDER BY status;
SAVEPOINT second_move;
DO $$
BEGIN
    -- Новая версия может указывать более раннее время, чем обе предыдущие.
    ASSERT move_defense(1,1,2,'2027-05-16 09:00+06','Более ранняя защита','coord')=7;
    ASSERT (SELECT v.starts_at FROM event e JOIN event_version v
        ON (e.project_id,e.id,e.current_rev)=(v.project_id,v.event_id,v.rev)
        WHERE e.project_id=1 AND e.id=1)='2027-05-16 09:00+06'::timestamptz;
    BEGIN
        UPDATE event_version SET starts_at='2027-05-19 10:00'
            WHERE project_id=1 AND event_id=1 AND rev=1;
        RAISE EXCEPTION 'History was overwritten';
    EXCEPTION WHEN SQLSTATE 'P1004' THEN NULL; END;
    BEGIN
        DELETE FROM event_version WHERE project_id=1 AND event_id=1 AND rev=1;
        RAISE EXCEPTION 'History was deleted';
    EXCEPTION WHEN SQLSTATE 'P1004' THEN NULL; END;
    ASSERT (SELECT count(*) FROM notice WHERE rev=2 AND status='superseded')=1;
    ASSERT (SELECT count(*) FROM notice WHERE rev=3 AND status='queued')=7;
    ASSERT (SELECT ends FROM practice WHERE participation_id=4)='2027-05-28';
END $$;
ROLLBACK TO second_move;
UPDATE notice SET status='accepted',attempts=2,receipt='ok' WHERE participation_id=7;
UPDATE event SET actual_at='2027-05-18 14:30' WHERE project_id=1;
UPDATE project SET phase='submitted' WHERE id=1;
INSERT INTO work_sample VALUES (4,1,'Проверка импорта','Дубликат отклонён','closed',false),
 (5,1,'Оформление','Проверено',NULL,false);
INSERT INTO review(participation_id,work_rev,rev,score,feedback,expert,entered_by,source_ref)
 VALUES (4,1,1,90,'Проверка пройдена','expert','coord','Протокол 1'),
        (5,1,1,NULL,'Ожидается','expert','coord','Протокол 2');
INSERT INTO grade(participation_id,work_rev,review_rev,rev,mark,teacher,entered_by,source_ref)
 VALUES (4,1,1,1,'Зачёт','teacher','coord','Ответ 1'),(5,1,1,1,'Зачёт','teacher','coord','Ответ 2');
INSERT INTO delivery(project_id,rev,file_ref,decision,decided_by,entered_by,source_ref)
 VALUES (1,1,'v1','revise','customer','coord','Ответ 3');
INSERT INTO document(id,policy_id,kind,file_ref) VALUES (1,1,'sheet','лист-1');
DO $$
BEGIN
    ASSERT NOT EXISTS(SELECT FROM ready_rows('coord',1,1));
    ASSERT NOT EXISTS(SELECT FROM ready_rows('coord',2,2));
    BEGIN
        PERFORM attach_row('coord',1,4);
        RAISE EXCEPTION 'Missing acceptance';
    EXCEPTION WHEN SQLSTATE 'P1003' THEN NULL; END;
END $$;
INSERT INTO delivery(project_id,rev,file_ref,decision,decided_by,entered_by,source_ref)
 VALUES (1,2,'v2','accepted','customer','coord','Ответ 4');
UPDATE project SET phase='ready' WHERE id=1;
-- С05 из группы Б. У этой кафедры другая форма, а приёмка для строки
-- необязательна. Проверяем отличие отсутствующего балла от выставленного 0.
SAVEPOINT missing_score;
DO $$
BEGIN
    ASSERT NOT EXISTS(SELECT FROM ready_rows('coord',2,2));
    INSERT INTO review(participation_id,work_rev,rev,score,feedback,expert,entered_by,source_ref)
        VALUES (5,1,2,0,'Ноль за критерий','expert','coord','Протокол 3');
    ASSERT NOT EXISTS(SELECT FROM ready_rows('coord',2,2));
    INSERT INTO grade(participation_id,work_rev,review_rev,rev,mark,teacher,entered_by,source_ref)
        VALUES (5,1,2,1,'Незачёт','teacher','coord','Ответ 5');
    ASSERT (SELECT count(*) FROM ready_rows('coord',2,2) WHERE participation_id=5)=1;
    ASSERT NOT EXISTS(SELECT FROM ready_rows('coord',1,1) WHERE participation_id=5);
END $$;
ROLLBACK TO missing_score;
SELECT * FROM ready_rows('coord',1,1);
SELECT attach_row('coord',1,4);
INSERT INTO project VALUES (12,1,NULL,'У00','2026-2',0,'Учебный проект','archived');
INSERT INTO participation VALUES (40,4,2,5,12,'2026-2','Тестировщик',NULL,false);
SELECT student_id,term,title,role_name,cohort_id FROM center_history('coord',1,4);
DO $$
BEGIN
    ASSERT NOT EXISTS(SELECT FROM ready_rows('restricted',1,1));
    ASSERT NOT EXISTS(SELECT FROM ready_rows('other',1,1));
    ASSERT NOT EXISTS(SELECT FROM center_history('other',1,4));
    ASSERT (SELECT array_agg(cohort_id ORDER BY term) FROM center_history('coord',1,4))=ARRAY[5,1];
    ASSERT (SELECT array_agg(role_name ORDER BY term) FROM center_history('coord',1,4))
        =ARRAY['Тестировщик','Разработчик'];
    ASSERT (SELECT public_sample IS NULL FROM track WHERE participation_id=4);
    ASSERT (SELECT count(*) FROM document_line)=1;
    ASSERT (SELECT count(*) FROM notice WHERE status='accepted')=7;
    INSERT INTO work_sample VALUES(4,2,'Следующая редакция','Проверено',NULL,false);
    ASSERT NOT EXISTS(SELECT FROM ready_rows('coord',1,1));
    ASSERT (SELECT work_rev FROM document_line WHERE document_id=1)=1;
END $$;
SELECT 'OK' AS result;
ROLLBACK;
