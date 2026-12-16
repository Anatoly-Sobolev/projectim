BEGIN;
SET LOCAL search_path = pilot, pg_temp;
SET LOCAL plpgsql.check_asserts = on;
SET LOCAL TIME ZONE 'Asia/Omsk';

INSERT INTO organization VALUES (1,'Центр','center',true),(2,'Вуз','university',false);
INSERT INTO department VALUES (1,2,'Кафедра 1');
INSERT INTO coordinator_scope VALUES ('coord',1,1);
INSERT INTO policy VALUES
    (1,1,1,'2026-12-18 17:00','Архив',false),
    (2,1,2,'2027-05-25 16:00','Лист А',false);
INSERT INTO cohort VALUES (5,2,1,1,'Д','2026-2'),(1,2,1,2,'А','2027-1');
INSERT INTO student VALUES (4,2,'С04'),(7,2,'С07');
INSERT INTO project VALUES
    (12,1,NULL,'У00','2026-2',0,'Практикум','ready'),
    (13,1,NULL,'У01','2027-1',0,'Практикум','active');
INSERT INTO participation VALUES (40,4,2,5,12,'2026-2','Тестировщик',NULL,true);
INSERT INTO work_sample VALUES (40,1,'Тестирование','Пройдено',NULL,false);
INSERT INTO review(participation_id,work_rev,rev,score,feedback,expert,entered_by,source_ref)
    VALUES (40,1,1,90,'Принято','expert','coord','R1');
INSERT INTO grade(participation_id,work_rev,review_rev,rev,mark,teacher,entered_by,source_ref)
    VALUES (40,1,1,1,'Зачёт','teacher','coord','G1');
INSERT INTO document(id,policy_id,cohort_id,center_id,created_by,kind,file_ref)
    VALUES (1,1,5,1,'coord','sheet','D1');
SELECT attach_row('coord',1,40);
UPDATE document SET sent_by='coord',sent_at='2026-12-18 15:00' WHERE id=1;
UPDATE participation SET active=false WHERE id=40;
INSERT INTO participation VALUES
    (4,4,2,1,13,'2027-1','Разработчик',NULL,true),
    (7,7,2,1,13,'2027-1','Тестировщик',NULL,false);

DO $$
BEGIN
    ASSERT (SELECT array_agg(cohort_id ORDER BY term) FROM center_history('coord',1,4))=ARRAY[5,1];
    ASSERT (SELECT d.cohort_id=5 AND a.cohort_id=5 AND a.student_id=4 AND d.sent_at IS NOT NULL
            FROM document d JOIN document_line l ON l.document_id=d.id
            JOIN participation a ON a.id=l.participation_id WHERE d.id=1);
    BEGIN
        UPDATE participation SET cohort_id=1 WHERE id=40;
        RAISE EXCEPTION 'M01: cross-term group accepted';
    EXCEPTION WHEN foreign_key_violation THEN NULL;
    END;
END $$;
SELECT 'M01 OK' AS result;

INSERT INTO event(project_id,id,current_rev) VALUES (13,1,1),(13,2,1);
INSERT INTO event_version(project_id,event_id,rev,starts_at,reason,actor)
    VALUES (13,1,1,'2027-05-17 10:00','План','coord'),(13,2,1,'2027-05-20 12:00','План','coord');
SET CONSTRAINTS ALL IMMEDIATE;
DO $$
BEGIN
    ASSERT move_defense(13,1,1,'2027-05-18 14:30','Первый перенос','coord')=1;
    ASSERT (SELECT count(*) FROM notice)=1;
    ASSERT EXISTS(SELECT FROM notice WHERE project_id=13 AND event_id=1 AND rev=2
                  AND participation_id=4 AND channel='messenger' AND status='queued');
    ASSERT (SELECT current_rev FROM event WHERE project_id=13 AND id=2)=1;
END $$;
SELECT 'M02 OK' AS result;

DO $$
BEGIN
    ASSERT move_defense(13,1,2,'2027-05-16 09:00','Второй перенос','coord')=1;
    UPDATE notice SET status='accepted',receipt='late',outcome_at='2027-05-16 08:00'
        WHERE (project_id,event_id,rev,participation_id,channel)=(13,1,2,4,'messenger')
          AND status IN ('queued','retry');
    ASSERT NOT FOUND;
    ASSERT (SELECT status FROM notice WHERE project_id=13 AND event_id=1 AND rev=2)='superseded';
    ASSERT (SELECT (via_channel,unresolved)=(0,1) FROM notice_coverage
            WHERE project_id=13 AND event_id=1 AND rev=3);
    UPDATE notice SET status='accepted',attempts=1,receipt='current',outcome_at='2027-05-16 08:05'
        WHERE (project_id,event_id,rev,participation_id,channel)=(13,1,3,4,'messenger')
          AND status='queued';
    ASSERT (SELECT (via_channel,unresolved)=(1,0) FROM notice_coverage
            WHERE project_id=13 AND event_id=1 AND rev=3);
END $$;
SELECT 'M03 OK' AS result;

UPDATE event SET actual_at='2027-05-16 09:00' WHERE project_id=13 AND id=1;
DO $$
BEGIN
    BEGIN
        PERFORM move_defense(13,1,3,'2027-05-19 10:00','После начала','coord');
        RAISE EXCEPTION 'M04: closed event moved';
    EXCEPTION WHEN SQLSTATE 'P1001' THEN NULL;
    END;
    ASSERT (SELECT current_rev FROM event WHERE project_id=13 AND id=1)=3;
    ASSERT (SELECT count(*) FROM event_version WHERE project_id=13 AND event_id=1)=3;
    ASSERT (SELECT count(*) FROM notice)=2;
END $$;
SELECT 'M04 OK' AS result;
ROLLBACK;
SELECT count(*) AS remaining FROM pilot.participation;
