SELECT count(*) AS labels, coalesce(sum(words),0) AS words,
       coalesce(sum(sentences),0) AS sentences,
       coalesce(round(1.0*sum(words)/sum(sentences),2),0) AS mean,
       count(*) FILTER (WHERE questions > 0) AS questioning
FROM labels;

SELECT section, term, SUM(amount) AS uses, count(*) AS coverage
FROM vocabulary
GROUP BY section,term
ORDER BY section,uses DESC,coverage DESC,term;

SELECT length, SUM(amount) AS hits
FROM distribution GROUP BY length ORDER BY length;

SELECT published, mode, added, total FROM editions ORDER BY id DESC LIMIT 12;
