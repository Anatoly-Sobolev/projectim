-- Дополнительные пробы в конце транзакции check.sql перед итоговым ROLLBACK.
-- После неё база остаётся пустой. Только для синтетической выборки.
DO $$
BEGIN
    INSERT INTO organization VALUES (15,'Второй вуз','university',false);
    INSERT INTO student VALUES (500,15,'С04');
    ASSERT (SELECT count(*) FROM student WHERE local_no='С04')=2;
    BEGIN
        INSERT INTO student VALUES (501,2,'С04');
        RAISE EXCEPTION 'Duplicate within one university accepted';
    EXCEPTION WHEN unique_violation THEN NULL; END;
    BEGIN
        INSERT INTO student VALUES (502,2,NULL);
        RAISE EXCEPTION 'NULL code accepted';
    EXCEPTION WHEN not_null_violation THEN NULL; END;
    -- Для модели допустимо отсутствие балла. Ноль является введённым баллом.
    INSERT INTO review(participation_id,work_rev,rev,score,feedback,expert,entered_by,source_ref)
        VALUES (5,1,7,0,'Минимум','expert','coord','Тест'),
               (5,1,8,100,'Максимум','expert','coord','Тест');
    ASSERT (SELECT array_agg(score ORDER BY rev) FROM review
            WHERE participation_id=5 AND rev IN (7,8))=ARRAY[0,100];
    DECLARE
        point int;
    BEGIN
        FOREACH point IN ARRAY ARRAY[-1,101] LOOP
            BEGIN
                INSERT INTO review(participation_id,work_rev,rev,score,feedback,expert,entered_by,source_ref)
                    VALUES (5,1,9,point,'Вне диапазона','expert','coord','Тест');
                RAISE EXCEPTION 'Out-of-range score accepted: %',point;
            EXCEPTION WHEN check_violation THEN NULL; END;
        END LOOP;
    END;
    UPDATE notice SET outcome_at='2027-05-18 14:29:59+06' WHERE participation_id=7;
    ASSERT (SELECT (via_channel,unresolved)=(7,0) FROM notice_coverage WHERE project_id=1);
    UPDATE notice SET outcome_at='2027-05-18 14:30:00+06' WHERE participation_id=7;
    ASSERT (SELECT (via_channel,unresolved)=(6,1) FROM notice_coverage WHERE project_id=1);
    UPDATE notice SET outcome_at='2027-05-18 14:30:01+06' WHERE participation_id=7;
    ASSERT (SELECT (via_channel,unresolved)=(6,1) FROM notice_coverage WHERE project_id=1);
END $$;
SELECT 'G OK | identity 2/1/NULL | score -1/0/100/101 | timely 7/6/6';
