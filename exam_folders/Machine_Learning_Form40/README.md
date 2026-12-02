# Machine Learning · Form40

This practice batch contains 30 synthetic, pre-aligned sheets (1200 × 1700 px). All candidates use the same 40-question answer key. The exam-code field on the sheets is empty. Candidate IDs ML001–ML030 are the filenames.

Open **Batch grading → Course → Machine Learning → Load 30 sample sheets → Grade selected (30)**. To import the files from disk, choose the **phieu** folder and select **Image already aligned to 1200 × 1700 px**.

Each correct answer earns 0.25 points. The candidates deliberately chose an incorrect answer on 896 of 1,200 questions (74.7%), with 25–34 incorrect answers per sheet. All candidates marked one answer per question.

## Off-center marks

Exactly four sheets contain one displaced mark each. The candidate intended the correct answer in all four cases. Offsets are measured from the template bubble center. The other 1,196 marks are centered.

| Candidate | Question | Offset | OMR status | Intended score | OMR score |
|---|---:|---|---|---:|---:|
| ML027 | 5 | 6 px right | VALID | 2.25 | 2.25 |
| ML028 | 16 | 10 px left | VALID | 2.50 | 2.50 |
| ML029 | 27 | 13 px up | UNCERTAIN | 1.50 | 1.25 |
| ML030 | 38 | 16 px down | BLANK | 3.75 | 3.50 |

The measured scores use the aligned-image grading path. See [grading_reference.csv](grading_reference.csv) for the intended and measured results for every candidate, [answer_key.json](answer_key.json) for the shared key, and [dataset.json](dataset.json) for the roster, intended answers and offsets.
