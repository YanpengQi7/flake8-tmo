# What it found in real projects

I ran the code of these projects against a local server that stops answering but
keeps the connection open. Every call was still waiting when I stopped it:

| Project | Reported line | Still waiting after |
|---|---|---|
| Airflow FTP provider 3.16.3, `FTPHook` and `FTPSHook` | [`ftp.py:92`](https://github.com/apache/airflow/blob/d307d6e9a445cf24fae1bf118f5f213fa2b89b38/providers/ftp/src/airflow/providers/ftp/hooks/ftp.py#L92), [`:333`](https://github.com/apache/airflow/blob/d307d6e9a445cf24fae1bf118f5f213fa2b89b38/providers/ftp/src/airflow/providers/ftp/hooks/ftp.py#L333), [`:337`](https://github.com/apache/airflow/blob/d307d6e9a445cf24fae1bf118f5f213fa2b89b38/providers/ftp/src/airflow/providers/ftp/hooks/ftp.py#L337) | 2 min |
| Airflow IMAP provider 3.13.2, `ImapHook` | [`imap.py:113`](https://github.com/apache/airflow/blob/d307d6e9a445cf24fae1bf118f5f213fa2b89b38/providers/imap/src/airflow/providers/imap/hooks/imap.py#L113), [`:115`](https://github.com/apache/airflow/blob/d307d6e9a445cf24fae1bf118f5f213fa2b89b38/providers/imap/src/airflow/providers/imap/hooks/imap.py#L115), [`:118`](https://github.com/apache/airflow/blob/d307d6e9a445cf24fae1bf118f5f213fa2b89b38/providers/imap/src/airflow/providers/imap/hooks/imap.py#L118), [`:120`](https://github.com/apache/airflow/blob/d307d6e9a445cf24fae1bf118f5f213fa2b89b38/providers/imap/src/airflow/providers/imap/hooks/imap.py#L120) | 2 min |
| Dagster 1.13.35, failure alerts by mail | [`alert.py:61`](https://github.com/dagster-io/dagster/blob/0706cc7f933f825ea3f66187156b1164620a7df9/python_modules/dagster/dagster/_utils/alert.py#L61), [`:76`](https://github.com/dagster-io/dagster/blob/0706cc7f933f825ea3f66187156b1164620a7df9/python_modules/dagster/dagster/_utils/alert.py#L76) | 2 min |
| dagster-mysql 0.29.35, `wait_for_connection` | [`utils.py:159`](https://github.com/dagster-io/dagster/blob/0706cc7f933f825ea3f66187156b1164620a7df9/python_modules/libraries/dagster-mysql/dagster_mysql/utils.py#L159) | 2 min |
| Feast 0.69.0, MySQL online store | [`mysql.py:51`](https://github.com/feast-dev/feast/blob/9fecb8b0aa6866b78e7ab542c3690099609b300c/sdk/python/feast/infra/online_stores/mysql_online_store/mysql.py#L51) | 2 min |
| Great Expectations 1.25.0, `EmailAction` | [`actions.py:915`](https://github.com/great-expectations/great_expectations/blob/8af0e83b93a538f6a7e6438efdaa892ad2fb4f00/great_expectations/checkpoint/actions.py#L915) | 2 min |
| prefect-email 0.5.2, `get_server` | [`credentials.py:204`](https://github.com/PrefectHQ/prefect/blob/8bf3b6013874753e0f6ec2883747a64369e9259b/src/integrations/prefect-email/prefect_email/credentials.py#L204) | 2 min |
| llama-index-readers-remote 0.7.0 | [`base.py:74`](https://github.com/run-llama/llama_index/blob/84453fa82764fb8053e4ab9e32d68be486f1230d/llama-index-integrations/readers/llama-index-readers-remote/llama_index/readers/remote/base.py#L74) | 2 min |

[`run_projects.py`](../evidence/run_projects.py)
repeats all rows with the released packages and prints the line that is still
waiting. This shows that a call can hang, not how often it does.
Something around it, such as a job timeout, may still end it.

I have proposed fixes for some of them:
[Airflow](https://github.com/apache/airflow/pull/80116) (FTP),
[Dagster](https://github.com/dagster-io/dagster/pull/34722) (mail alerts),
[Prefect](https://github.com/PrefectHQ/prefect/pull/24753) and
[Feast](https://github.com/feast-dev/feast/pull/7569). All four were open and
not merged on December 31, 2026.

All rows except Airflow come from running the tool on 32 popular projects. Version
0.6.0 reports something in 25 of them, 108 calls in all.
[The scan](../evidence/scan_projects.md)
lists every project, commit and report, and
[`scan_projects.py`](../evidence/scan_projects.py)
repeats it.

## How many of the reports are wrong?

Claude, an AI model, read the source of all 92
reports of version 0.4.0. No person has checked its answers. 78 were right, 6 are right
only with redis-py below 8, and 8 were wrong because the code never connects. Version
0.5.0 fixes 2 of those 8 and adds 8 reports, and 0.6.0 adds 10. Those 18 were read the same
way: 17 are right, and one is right only with redis-py below 8.
Of the 78, 56 are in product code and the others in build scripts and tests, where a hang
matters less.

Together, for the 108 reports of version 0.6.0: 95 are right (69 of them in product code), 7 are
right only with redis-py below 8, and 6 are wrong.

[The list](../evidence/scan_verdicts.md)
gives a reason for each one.
