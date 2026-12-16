-- PostgreSQL 18. Учебная модель ядра. Запускать в новой тестовой БД.
-- Пользователи работают через API. Параметры сотрудника берутся из его сессии.
CREATE SCHEMA pilot;
SET search_path = pilot, public;

CREATE TABLE organization (
    id int PRIMARY KEY,
    name text NOT NULL,
    kind text NOT NULL CHECK (kind IN ('center','university','company')),
    center_entry_only boolean NOT NULL DEFAULT false
);
CREATE TABLE department (
    id int PRIMARY KEY,
    university_id int NOT NULL REFERENCES organization,
    name text NOT NULL,
    UNIQUE (id, university_id)
);
CREATE TABLE policy (
    id int PRIMARY KEY,
    department_id int NOT NULL REFERENCES department,
    revision int NOT NULL CHECK (revision > 0),
    due_at timestamptz NOT NULL,
    form text NOT NULL,
    require_acceptance boolean NOT NULL,
    UNIQUE (department_id, revision),
    UNIQUE (id, department_id)
);
CREATE TABLE cohort (
    id int PRIMARY KEY,
    university_id int NOT NULL,
    department_id int NOT NULL,
    policy_id int NOT NULL,
    code text NOT NULL,
    term text NOT NULL,
    FOREIGN KEY (department_id,university_id) REFERENCES department(id,university_id),
    FOREIGN KEY (policy_id,department_id) REFERENCES policy(id,department_id),
    UNIQUE (department_id,code,term),
    UNIQUE (id,university_id,term)
);
-- Одно досье на человека в пределах вуза. При переводе в другой вуз нужно
-- отдельное основание для связи записей. По ФИО ничего не объединяем.
CREATE TABLE student (
    id int PRIMARY KEY,
    university_id int NOT NULL REFERENCES organization,
    local_no text NOT NULL,
    UNIQUE (university_id,local_no),
    UNIQUE (id,university_id)
);
CREATE TABLE project (
    id int PRIMARY KEY,
    center_id int NOT NULL REFERENCES organization,
    company_id int REFERENCES organization,
    title text NOT NULL CHECK (btrim(title) <> ''),
    term text NOT NULL,
    level int NOT NULL CHECK (level BETWEEN 0 AND 2),
    brief text NOT NULL,
    phase text NOT NULL CHECK (phase IN ('draft','staffing','active','defense',
        'defended','submitted','revision','ready','archived')),
    CHECK ((level=0) = (company_id IS NULL)),
    UNIQUE (id,term)
);
CREATE TABLE participation (
    id int PRIMARY KEY,
    student_id int NOT NULL,
    university_id int NOT NULL,
    cohort_id int NOT NULL,
    project_id int NOT NULL,
    term text NOT NULL,
    role_name text NOT NULL,
    admission text,
    active boolean NOT NULL DEFAULT true,
    FOREIGN KEY (student_id, university_id) REFERENCES student(id, university_id),
    FOREIGN KEY (cohort_id, university_id, term) REFERENCES cohort(id, university_id, term),
    FOREIGN KEY (project_id, term) REFERENCES project(id, term),
    UNIQUE (project_id,student_id),
    UNIQUE (id,project_id)
);
CREATE TABLE practice (
    participation_id int PRIMARY KEY REFERENCES participation,
    supervisor text NOT NULL,
    starts date NOT NULL,
    ends date NOT NULL CHECK (ends>=starts),
    agreement_ref text NOT NULL
);
-- Область ответственности координатора задаётся парой центр + кафедра.
CREATE TABLE coordinator_scope (
    actor text NOT NULL,
    center_id int REFERENCES organization,
    department_id int REFERENCES department,
    PRIMARY KEY (actor,center_id,department_id)
);
CREATE TABLE event (
    project_id int REFERENCES project,
    id int,
    current_rev int NOT NULL CHECK (current_rev>0),
    actual_at timestamptz,
    PRIMARY KEY (project_id,id)
);
CREATE TABLE event_version (
    project_id int,
    event_id int,
    rev int CHECK (rev>0),
    starts_at timestamptz NOT NULL,
    reason text NOT NULL CHECK (btrim(reason)<>''),
    actor text NOT NULL,
    recorded_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (project_id,event_id,rev),
    FOREIGN KEY (project_id,event_id) REFERENCES event
);
ALTER TABLE event ADD FOREIGN KEY (project_id,id,current_rev)
    REFERENCES event_version DEFERRABLE INITIALLY DEFERRED;
-- Исправление даты всегда создаёт новую версию. Исходная дата нужна
-- для проверки истории и объяснения отправленных ранее оповещений.
CREATE FUNCTION keep_event_history() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'Create a new event version instead' USING ERRCODE='P1004';
END $$;
CREATE TRIGGER event_version_readonly BEFORE UPDATE OR DELETE ON event_version
    FOR EACH ROW EXECUTE FUNCTION keep_event_history();

-- Снимок очереди. Состояние относится к каналу, а не к прочтению студентом.
CREATE TABLE notice (
    project_id int,
    event_id int,
    rev int,
    participation_id int,
    channel text NOT NULL,
    status text NOT NULL DEFAULT 'queued'
        CHECK(status IN ('queued','accepted','retry','superseded','manual')),
    attempts int NOT NULL DEFAULT 0 CHECK(attempts>=0),
    receipt text,
    PRIMARY KEY (project_id,event_id,rev,participation_id,channel),
    FOREIGN KEY (project_id,event_id,rev) REFERENCES event_version,
    FOREIGN KEY (participation_id,project_id) REFERENCES participation(id,project_id),
    CHECK(status NOT IN ('accepted','manual') OR nullif(btrim(receipt),'') IS NOT NULL)
);
CREATE INDEX notice_pending ON notice (project_id,event_id,rev)
    WHERE status IN ('queued','retry');

CREATE FUNCTION move_defense(p int,e int,expected int,dt timestamptz,why text,who text)
RETURNS int LANGUAGE plpgsql SET search_path = pilot, pg_temp AS $$
DECLARE n int;
BEGIN
    PERFORM 1 FROM event WHERE project_id=p AND id=e AND current_rev=expected
        AND actual_at IS NULL FOR UPDATE;
    IF NOT FOUND THEN RAISE EXCEPTION 'Stale or closed event' USING ERRCODE='P1001'; END IF;
    IF NOT EXISTS (SELECT FROM participation WHERE project_id=p AND active)
        OR EXISTS (
        SELECT FROM participation a JOIN cohort g ON g.id=a.cohort_id
        JOIN project j ON j.id=a.project_id
        WHERE a.project_id=p AND a.active AND NOT EXISTS (
            SELECT FROM coordinator_scope s WHERE s.actor=who AND s.center_id=j.center_id
            AND s.department_id=g.department_id))
    THEN RAISE EXCEPTION 'Scope does not cover the team' USING ERRCODE='P1002'; END IF;
    INSERT INTO event_version(project_id,event_id,rev,starts_at,reason,actor)
        VALUES (p,e,expected+1,dt,why,who);
    UPDATE event SET current_rev=expected+1 WHERE project_id=p AND id=e;
    UPDATE notice SET status='superseded'
        WHERE project_id=p AND event_id=e AND status IN ('queued','retry');
    INSERT INTO notice(project_id,event_id,rev,participation_id,channel)
        SELECT p,e,expected+1,id,'messenger' FROM participation
        WHERE project_id=p AND active;
    GET DIAGNOSTICS n=ROW_COUNT;
    RETURN n;
END $$;

CREATE TABLE work_sample (
    participation_id int REFERENCES participation,
    rev int CHECK(rev>0),
    contribution text NOT NULL,
    test_result text NOT NULL,
    file_ref text,
    can_share boolean NOT NULL DEFAULT false,
    PRIMARY KEY (participation_id,rev)
);
-- В демонстрации один обязательный критерий на работу.
CREATE TABLE review (
    participation_id int,
    work_rev int,
    rev int CHECK(rev>0),
    score int CHECK(score BETWEEN 0 AND 100),
    feedback text NOT NULL,
    expert text NOT NULL,
    entered_by text NOT NULL,
    source_ref text NOT NULL,
    recorded_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (participation_id,work_rev,rev),
    FOREIGN KEY (participation_id,work_rev) REFERENCES work_sample
);
CREATE TABLE grade (
    participation_id int,
    work_rev int,
    review_rev int,
    rev int CHECK(rev>0),
    mark text NOT NULL CHECK (btrim(mark)<>''),
    teacher text NOT NULL,
    entered_by text NOT NULL,
    source_ref text NOT NULL,
    recorded_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (participation_id,work_rev,review_rev,rev),
    FOREIGN KEY (participation_id,work_rev,review_rev) REFERENCES review
);
CREATE TABLE delivery (
    project_id int REFERENCES project,
    rev int CHECK(rev>0),
    file_ref text NOT NULL,
    decision text NOT NULL CHECK(decision IN ('waiting','accepted','revise')),
    decided_by text,
    entered_by text NOT NULL,
    source_ref text,
    recorded_at timestamptz NOT NULL DEFAULT now(),
    CHECK(decision='waiting' OR (decided_by IS NOT NULL AND source_ref IS NOT NULL)),
    PRIMARY KEY (project_id,rev)
);
CREATE TABLE document (
    id int PRIMARY KEY,
    policy_id int NOT NULL REFERENCES policy,
    kind text NOT NULL CHECK(kind IN ('sheet','certificate','practice')),
    file_ref text NOT NULL,
    sent_at timestamptz,
    received_at timestamptz,
    CHECK(received_at IS NULL OR (sent_at IS NOT NULL AND received_at>=sent_at))
);
CREATE TABLE document_line (
    document_id int REFERENCES document,
    participation_id int,
    work_rev int NOT NULL,
    review_rev int NOT NULL,
    grade_rev int NOT NULL,
    PRIMARY KEY(document_id,participation_id),
    FOREIGN KEY(participation_id,work_rev,review_rev,grade_rev) REFERENCES grade
);
-- Личная история, включая прошлые участия. Фильтры приложения задают область просмотра.
CREATE VIEW track AS
SELECT a.student_id, a.project_id, a.id AS participation_id, a.term, a.role_name,
       a.cohort_id, g.department_id, j.center_id, j.title, w.contribution,
       w.test_result, r.feedback, CASE WHEN w.can_share THEN w.file_ref END AS public_sample
FROM participation a JOIN cohort g ON g.id=a.cohort_id JOIN project j ON j.id=a.project_id
LEFT JOIN LATERAL (SELECT * FROM work_sample WHERE participation_id=a.id
    ORDER BY rev DESC LIMIT 1) w ON true
LEFT JOIN LATERAL (SELECT * FROM review WHERE participation_id=a.id AND work_rev=w.rev
    ORDER BY rev DESC LIMIT 1) r ON true;

-- Только последние редакции. Новая версия работы требует новой экспертизы и оценки.
CREATE FUNCTION ready_rows(who text,dept int,policy_no int)
RETURNS TABLE (participation_id int,work_rev int,review_rev int,grade_rev int)
LANGUAGE sql STABLE SET search_path=pilot,pg_temp AS $$
SELECT a.id,w.rev,r.rev,m.rev
FROM participation a
JOIN project j ON j.id=a.project_id
JOIN cohort g ON g.id=a.cohort_id
JOIN policy k ON k.id=g.policy_id
JOIN coordinator_scope s ON s.actor=who AND s.department_id=g.department_id AND s.center_id=j.center_id
JOIN LATERAL (SELECT * FROM work_sample WHERE participation_id=a.id ORDER BY rev DESC LIMIT 1) w ON true
JOIN LATERAL (SELECT * FROM review WHERE participation_id=a.id AND work_rev=w.rev
    ORDER BY rev DESC LIMIT 1) r ON true
JOIN LATERAL (SELECT * FROM grade WHERE participation_id=a.id AND work_rev=w.rev AND review_rev=r.rev
    ORDER BY rev DESC LIMIT 1) m ON true
LEFT JOIN LATERAL (SELECT * FROM delivery WHERE project_id=j.id ORDER BY rev DESC LIMIT 1) d ON true
WHERE g.department_id=dept AND k.id=policy_no AND r.score IS NOT NULL
 AND (j.company_id IS NULL OR NOT k.require_acceptance OR d.decision='accepted')
 AND (j.level=0 OR nullif(btrim(a.admission),'') IS NOT NULL)
 AND a.active
$$;

-- Сотрудник центра видит участия в доверенных кафедрах своего центра.
CREATE FUNCTION center_history(who text,center_no int,student_no int)
RETURNS SETOF track LANGUAGE sql STABLE SET search_path=pilot,pg_temp AS $$
    SELECT t.* FROM track t
    JOIN coordinator_scope s ON s.actor=who AND s.department_id=t.department_id
        AND s.center_id=t.center_id
    WHERE t.student_id=student_no AND t.center_id=center_no
    ORDER BY t.term,t.participation_id
$$;

-- Издавать нужно от имени действующего координатора. В продуктивной системе
-- роль API получает только нужные процедуры, реквизиты подключения закрыты от клиентов.
CREATE FUNCTION attach_row(who text,doc int,participation_no int)
RETURNS void LANGUAGE plpgsql SET search_path=pilot,pg_temp AS $$
BEGIN
    INSERT INTO document_line
    SELECT d.id,x.* FROM document d JOIN policy k ON k.id=d.policy_id
        CROSS JOIN LATERAL ready_rows(who,k.department_id,k.id) x
        WHERE d.id=doc AND d.sent_at IS NULL AND x.participation_id=participation_no;
    IF NOT FOUND THEN RAISE EXCEPTION 'Row not allowed' USING ERRCODE='P1003'; END IF;
END $$;
