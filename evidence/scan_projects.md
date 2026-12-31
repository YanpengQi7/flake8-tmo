# Scan of 32 projects

Made by [`scan_projects.py`](scan_projects.py) with flake8-tmo 0.6.0 and Python 3.14.

**25 of 32 projects have a report, 108 reports in all.** A report says that a call has no timeout. It does not say
that the call hangs in practice, and most of these were not tried.

Directories with these names were skipped: tests, test, examples, example, docs, testing, scripts, benchmarks, benchmark, cookbook.

| Project | Commit | Reports |
|---|---|---|
| apache/superset | [`bee496a`](https://github.com/apache/superset/tree/bee496ab302838a6230b627f965e5054f3a4033b) | 1 |
| getsentry/sentry | [`9daf147`](https://github.com/getsentry/sentry/tree/9daf14768eedd421436cde835fde598ef6b4cb16) | 1 |
| PostHog/posthog | [`91bf421`](https://github.com/PostHog/posthog/tree/91bf421c3992a75773e7b2a5194978f76b57fa22) | 6 |
| mlflow/mlflow | [`e9e44f4`](https://github.com/mlflow/mlflow/tree/e9e44f4835e3f648354723cfba41d34cd21af862) | 4 |
| dagster-io/dagster | [`0706cc7`](https://github.com/dagster-io/dagster/tree/0706cc7f933f825ea3f66187156b1164620a7df9) | 8 |
| PrefectHQ/prefect | [`8bf3b60`](https://github.com/PrefectHQ/prefect/tree/8bf3b6013874753e0f6ec2883747a64369e9259b) | 4 |
| langgenius/dify | [`071b28f`](https://github.com/langgenius/dify/tree/071b28f2961ea101a2d2f62433d8ff035bca0546) | 8 |
| open-webui/open-webui | [`8f8ff29`](https://github.com/open-webui/open-webui/tree/8f8ff29b4c6e869049ccc915b2d73ab5ff3f03d4) | 3 |
| BerriAI/litellm | [`3eab5fe`](https://github.com/BerriAI/litellm/tree/3eab5fea2911a63d251f7d9a59fdee2661df22b0) | 0 |
| ray-project/ray | [`7c61b66`](https://github.com/ray-project/ray/tree/7c61b6667574f3d017d5d6fb17ed84183253af35) | 8 |
| run-llama/llama_index | [`84453fa`](https://github.com/run-llama/llama_index/tree/84453fa82764fb8053e4ab9e32d68be486f1230d) | 6 |
| langchain-ai/langchain | [`a561b67`](https://github.com/langchain-ai/langchain/tree/a561b67a812d4c5d4fb6fc2a108e7da8d6a1c68e) | 0 |
| langchain-ai/langgraph | [`5069018`](https://github.com/langchain-ai/langgraph/tree/5069018864d5f07dd862dce5deceed63de5523da) | 2 |
| mem0ai/mem0 | [`01e7109`](https://github.com/mem0ai/mem0/tree/01e71093f862b7a76d83384433f7be3a955da06e) | 0 |
| celery/kombu | [`93f1a75`](https://github.com/celery/kombu/tree/93f1a752d7d50ea26e850473edd560479a3fdfb9) | 6 |
| celery/celery | [`a81ddb8`](https://github.com/celery/celery/tree/a81ddb86eb84ee395cc776ee18caa4b226ffcfc5) | 1 |
| home-assistant/core | [`373c94d`](https://github.com/home-assistant/core/tree/373c94d9fb359549ceb48682f9a2d7804762b8bc) | 3 |
| saltstack/salt | [`e25996f`](https://github.com/saltstack/salt/tree/e25996f4fcc9b9639e6f518d04921b687a4d336e) | 14 (not every file could be checked) |
| ansible-collections/community.general | [`8427b62`](https://github.com/ansible-collections/community.general/tree/8427b628b71fea72c784b67b42d3056aefa4d4bc) | 5 |
| frappe/frappe | [`a2ee06c`](https://github.com/frappe/frappe/tree/a2ee06c498faeb71cebcb1ffd16c7b6ca69cd9a5) | 1 |
| netbox-community/netbox | [`d0ccb7f`](https://github.com/netbox-community/netbox/tree/d0ccb7fe26ce1ce9397ea8c2a02857287a751dd1) | 0 |
| paperless-ngx/paperless-ngx | [`63f3258`](https://github.com/paperless-ngx/paperless-ngx/tree/63f3258b67a5eaebe405d8bbefd3f1ecdda133d5) | 1 |
| zulip/zulip | [`f1ccab1`](https://github.com/zulip/zulip/tree/f1ccab18986b911ad941f1c5567c33e926e014ae) | 4 |
| deepset-ai/haystack | [`1a48575`](https://github.com/deepset-ai/haystack/tree/1a48575e134e80d0666cb22af7b8ffeeef4a9b61) | 0 |
| crewAIInc/crewAI | [`7122963`](https://github.com/crewAIInc/crewAI/tree/7122963e4f05905a6c9581f8669830f362b4c5a6) | 2 (not every file could be checked) |
| infiniflow/ragflow | [`1bb52b8`](https://github.com/infiniflow/ragflow/tree/1bb52b867c61c113b5d909281ac341922a8ed0cd) | 0 |
| chroma-core/chroma | [`de23e66`](https://github.com/chroma-core/chroma/tree/de23e66316caa9edbc571427c9d9e617a8abf458) | 2 |
| feast-dev/feast | [`9fecb8b`](https://github.com/feast-dev/feast/tree/9fecb8b0aa6866b78e7ab542c3690099609b300c) | 1 |
| great-expectations/great_expectations | [`8af0e83`](https://github.com/great-expectations/great_expectations/tree/8af0e83b93a538f6a7e6438efdaa892ad2fb4f00) | 8 |
| LMCache/LMCache | [`8cfce60`](https://github.com/LMCache/LMCache/tree/8cfce6020013085f8f28c8a1a1224fc32854d586) | 0 |
| vllm-project/vllm | [`f3068dd`](https://github.com/vllm-project/vllm/tree/f3068dd7bc7eb2628c27b719caae32db0ee792d3) | 7 |
| sgl-project/sglang | [`b65e8aa`](https://github.com/sgl-project/sglang/tree/b65e8aa8d5a5ceb0d5c90a77297426ab99fec147) | 2 |

## apache/superset

- [`superset/commands/dataset/importers/v1/utils.py:1514`](https://github.com/apache/superset/blob/bee496ab302838a6230b627f965e5054f3a4033b/superset/commands/dataset/importers/v1/utils.py#L1514) TMO501 urllib.request.build_opener.open without timeout can block forever

## getsentry/sentry

- [`src/apigw/db.py:30`](https://github.com/getsentry/sentry/blob/9daf14768eedd421436cde835fde598ef6b4cb16/src/apigw/db.py#L30) TMO201 asyncpg.create_pool without command_timeout: queries can block forever

## PostHog/posthog

- [`.semgrep/rules/devex/vendor-api-hosts-go-through-egress.py:46`](https://github.com/PostHog/posthog/blob/91bf421c3992a75773e7b2a5194978f76b57fa22/.semgrep/rules/devex/vendor-api-hosts-go-through-egress.py#L46) TMO501 urllib.request.urlopen without timeout can block forever
- [`posthog/dags/postgres_to_clickhouse_etl.py:137`](https://github.com/PostHog/posthog/blob/91bf421c3992a75773e7b2a5194978f76b57fa22/posthog/dags/postgres_to_clickhouse_etl.py#L137) TMO202 psycopg2.connect without connect_timeout can block forever while connecting
- [`products/warehouse_sources/backend/temporal/data_imports/sources/mongodb/test_mongo.py:201`](https://github.com/PostHog/posthog/blob/91bf421c3992a75773e7b2a5194978f76b57fa22/products/warehouse_sources/backend/temporal/data_imports/sources/mongodb/test_mongo.py#L201) TMO301 pymongo.MongoClient without timeoutMS or socketTimeoutMS: operations can block forever
- [`products/warehouse_sources/backend/temporal/data_imports/sources/mongodb/test_mongo.py:227`](https://github.com/PostHog/posthog/blob/91bf421c3992a75773e7b2a5194978f76b57fa22/products/warehouse_sources/backend/temporal/data_imports/sources/mongodb/test_mongo.py#L227) TMO301 pymongo.MongoClient without timeoutMS or socketTimeoutMS: operations can block forever
- [`products/warehouse_sources/backend/temporal/data_imports/sources/mongodb/test_mongo.py:241`](https://github.com/PostHog/posthog/blob/91bf421c3992a75773e7b2a5194978f76b57fa22/products/warehouse_sources/backend/temporal/data_imports/sources/mongodb/test_mongo.py#L241) TMO301 pymongo.MongoClient without timeoutMS or socketTimeoutMS: operations can block forever
- [`products/warehouse_sources/backend/temporal/data_imports/sources/mongodb/test_mongo.py:276`](https://github.com/PostHog/posthog/blob/91bf421c3992a75773e7b2a5194978f76b57fa22/products/warehouse_sources/backend/temporal/data_imports/sources/mongodb/test_mongo.py#L276) TMO301 pymongo.MongoClient without timeoutMS or socketTimeoutMS: operations can block forever

## mlflow/mlflow

- [`bin/install.py:206`](https://github.com/mlflow/mlflow/blob/e9e44f4835e3f648354723cfba41d34cd21af862/bin/install.py#L206) TMO501 urllib.request.urlopen without timeout can block forever
- [`dev/classify_flaky_tests.py:161`](https://github.com/mlflow/mlflow/blob/e9e44f4835e3f648354723cfba41d34cd21af862/dev/classify_flaky_tests.py#L161) TMO501 urllib.request.urlopen without timeout can block forever
- [`dev/generate_protos.py:275`](https://github.com/mlflow/mlflow/blob/e9e44f4835e3f648354723cfba41d34cd21af862/dev/generate_protos.py#L275) TMO501 urllib.request.urlretrieve has no timeout argument and can block forever
- [`mlflow/store/artifact/ftp_artifact_repo.py:41`](https://github.com/mlflow/mlflow/blob/e9e44f4835e3f648354723cfba41d34cd21af862/mlflow/store/artifact/ftp_artifact_repo.py#L41) TMO501 ftplib.FTP.connect without timeout can block forever

## dagster-io/dagster

- [`integration_tests/python_modules/dagster-k8s-test-infra/dagster_k8s_test_infra/cluster.py:176`](https://github.com/dagster-io/dagster/blob/0706cc7f933f825ea3f66187156b1164620a7df9/integration_tests/python_modules/dagster-k8s-test-infra/dagster_k8s_test_infra/cluster.py#L176) TMO202 psycopg2.connect without connect_timeout can block forever while connecting
- [`python_modules/dagster/dagster/_utils/alert.py:61`](https://github.com/dagster-io/dagster/blob/0706cc7f933f825ea3f66187156b1164620a7df9/python_modules/dagster/dagster/_utils/alert.py#L61) TMO501 smtplib.SMTP_SSL without timeout can block forever
- [`python_modules/dagster/dagster/_utils/alert.py:76`](https://github.com/dagster-io/dagster/blob/0706cc7f933f825ea3f66187156b1164620a7df9/python_modules/dagster/dagster/_utils/alert.py#L76) TMO501 smtplib.SMTP without timeout can block forever
- [`python_modules/libraries/dagster-mysql/dagster_mysql/utils.py:41`](https://github.com/dagster-io/dagster/blob/0706cc7f933f825ea3f66187156b1164620a7df9/python_modules/libraries/dagster-mysql/dagster_mysql/utils.py#L41) TMO204 mysql.connector.connect without connection_timeout can block forever while connecting
- [`python_modules/libraries/dagster-mysql/dagster_mysql/utils.py:159`](https://github.com/dagster-io/dagster/blob/0706cc7f933f825ea3f66187156b1164620a7df9/python_modules/libraries/dagster-mysql/dagster_mysql/utils.py#L159) TMO204 mysql.connector.connect without connection_timeout can block forever while connecting
- [`python_modules/libraries/dagster-postgres/dagster_postgres_tests/test_auth.py:113`](https://github.com/dagster-io/dagster/blob/0706cc7f933f825ea3f66187156b1164620a7df9/python_modules/libraries/dagster-postgres/dagster_postgres_tests/test_auth.py#L113) TMO205 sqlalchemy.create_engine: psycopg2 without connect_timeout can block forever while connecting
- [`python_modules/libraries/dagster-ssh/dagster_ssh_tests/ssh_server.py:42`](https://github.com/dagster-io/dagster/blob/0706cc7f933f825ea3f66187156b1164620a7df9/python_modules/libraries/dagster-ssh/dagster_ssh_tests/ssh_server.py#L42) TMO501 socket.create_connection without timeout can block forever
- [`python_modules/libraries/dagster-ssh/dagster_ssh_tests/test_tunnel_host_keys.py:183`](https://github.com/dagster-io/dagster/blob/0706cc7f933f825ea3f66187156b1164620a7df9/python_modules/libraries/dagster-ssh/dagster_ssh_tests/test_tunnel_host_keys.py#L183) TMO501 socket.create_connection without timeout can block forever

## PrefectHQ/prefect

- [`load_testing/track_cnx.py:78`](https://github.com/PrefectHQ/prefect/blob/8bf3b6013874753e0f6ec2883747a64369e9259b/load_testing/track_cnx.py#L78) TMO201 asyncpg.connect without command_timeout: queries can block forever
- [`src/integrations/prefect-email/prefect_email/credentials.py:194`](https://github.com/PrefectHQ/prefect/blob/8bf3b6013874753e0f6ec2883747a64369e9259b/src/integrations/prefect-email/prefect_email/credentials.py#L194) TMO501 smtplib.SMTP without timeout can block forever
- [`src/integrations/prefect-email/prefect_email/credentials.py:202`](https://github.com/PrefectHQ/prefect/blob/8bf3b6013874753e0f6ec2883747a64369e9259b/src/integrations/prefect-email/prefect_email/credentials.py#L202) TMO501 smtplib.SMTP_SSL without timeout can block forever
- [`src/integrations/prefect-email/prefect_email/credentials.py:204`](https://github.com/PrefectHQ/prefect/blob/8bf3b6013874753e0f6ec2883747a64369e9259b/src/integrations/prefect-email/prefect_email/credentials.py#L204) TMO501 smtplib.SMTP without timeout can block forever

## langgenius/dify

- [`api/providers/vdb/vdb-analyticdb/src/dify_vdb_analyticdb/analyticdb_vector_sql.py:78`](https://github.com/langgenius/dify/blob/071b28f2961ea101a2d2f62433d8ff035bca0546/api/providers/vdb/vdb-analyticdb/src/dify_vdb_analyticdb/analyticdb_vector_sql.py#L78) TMO202 psycopg2.pool.SimpleConnectionPool without connect_timeout can block forever while connecting
- [`api/providers/vdb/vdb-analyticdb/src/dify_vdb_analyticdb/analyticdb_vector_sql.py:101`](https://github.com/langgenius/dify/blob/071b28f2961ea101a2d2f62433d8ff035bca0546/api/providers/vdb/vdb-analyticdb/src/dify_vdb_analyticdb/analyticdb_vector_sql.py#L101) TMO202 psycopg2.connect without connect_timeout can block forever while connecting
- [`api/providers/vdb/vdb-opengauss/src/dify_vdb_opengauss/opengauss.py:115`](https://github.com/langgenius/dify/blob/071b28f2961ea101a2d2f62433d8ff035bca0546/api/providers/vdb/vdb-opengauss/src/dify_vdb_opengauss/opengauss.py#L115) TMO202 psycopg2.pool.SimpleConnectionPool without connect_timeout can block forever while connecting
- [`api/providers/vdb/vdb-pgvecto-rs/src/dify_vdb_pgvecto_rs/pgvecto_rs.py:57`](https://github.com/langgenius/dify/blob/071b28f2961ea101a2d2f62433d8ff035bca0546/api/providers/vdb/vdb-pgvecto-rs/src/dify_vdb_pgvecto_rs/pgvecto_rs.py#L57) TMO205 sqlalchemy.create_engine: psycopg2 without connect_timeout can block forever while connecting
- [`api/providers/vdb/vdb-pgvector/src/dify_vdb_pgvector/pgvector.py:91`](https://github.com/langgenius/dify/blob/071b28f2961ea101a2d2f62433d8ff035bca0546/api/providers/vdb/vdb-pgvector/src/dify_vdb_pgvector/pgvector.py#L91) TMO202 psycopg2.pool.SimpleConnectionPool without connect_timeout can block forever while connecting
- [`api/providers/vdb/vdb-relyt/src/dify_vdb_relyt/relyt_vector.py:63`](https://github.com/langgenius/dify/blob/071b28f2961ea101a2d2f62433d8ff035bca0546/api/providers/vdb/vdb-relyt/src/dify_vdb_relyt/relyt_vector.py#L63) TMO205 sqlalchemy.create_engine: psycopg2 without connect_timeout can block forever while connecting
- [`api/providers/vdb/vdb-tidb-vector/src/dify_vdb_tidb_vector/tidb_vector.py:85`](https://github.com/langgenius/dify/blob/071b28f2961ea101a2d2f62433d8ff035bca0546/api/providers/vdb/vdb-tidb-vector/src/dify_vdb_tidb_vector/tidb_vector.py#L85) TMO205 sqlalchemy.create_engine: PyMySQL without read_timeout can block forever
- [`api/providers/vdb/vdb-vastbase/src/dify_vdb_vastbase/vastbase_vector.py:98`](https://github.com/langgenius/dify/blob/071b28f2961ea101a2d2f62433d8ff035bca0546/api/providers/vdb/vdb-vastbase/src/dify_vdb_vastbase/vastbase_vector.py#L98) TMO202 psycopg2.pool.SimpleConnectionPool without connect_timeout can block forever while connecting

## open-webui/open-webui

- [`backend/lock-licenses.py:34`](https://github.com/open-webui/open-webui/blob/8f8ff29b4c6e869049ccc915b2d73ab5ff3f03d4/backend/lock-licenses.py#L34) TMO501 urllib.request.urlopen without timeout can block forever
- [`backend/open_webui/routers/auths.py:491`](https://github.com/open-webui/open-webui/blob/8f8ff29b4c6e869049ccc915b2d73ab5ff3f03d4/backend/open_webui/routers/auths.py#L491) TMO502 ldap3.Connection without receive_timeout can block forever
- [`backend/open_webui/routers/auths.py:606`](https://github.com/open-webui/open-webui/blob/8f8ff29b4c6e869049ccc915b2d73ab5ff3f03d4/backend/open_webui/routers/auths.py#L606) TMO502 ldap3.Connection without receive_timeout can block forever

## ray-project/ray

- [`doc/source/custom_directives.py:148`](https://github.com/ray-project/ray/blob/7c61b6667574f3d017d5d6fb17ed84183253af35/doc/source/custom_directives.py#L148) TMO501 urllib.request.urlretrieve has no timeout argument and can block forever
- [`python/ray/_private/services.py:857`](https://github.com/ray-project/ray/blob/7c61b6667574f3d017d5d6fb17ed84183253af35/python/ray/_private/services.py#L857) TMO101 redis.StrictRedis without socket_timeout can block forever (redis-py < 8)
- [`python/ray/autoscaler/_private/gcp/config.py:268`](https://github.com/ray-project/ray/blob/7c61b6667574f3d017d5d6fb17ed84183253af35/python/ray/autoscaler/_private/gcp/config.py#L268) TMO403 httplib2.Http without timeout: requests can block forever
- [`python/ray/autoscaler/_private/gcp/node.py:339`](https://github.com/ray-project/ray/blob/7c61b6667574f3d017d5d6fb17ed84183253af35/python/ray/autoscaler/_private/gcp/node.py#L339) TMO403 httplib2.Http without timeout: requests can block forever
- [`python/ray/autoscaler/_private/gcp/node.py:641`](https://github.com/ray-project/ray/blob/7c61b6667574f3d017d5d6fb17ed84183253af35/python/ray/autoscaler/_private/gcp/node.py#L641) TMO403 httplib2.Http without timeout: requests can block forever
- [`python/ray/serve/_private/broker.py:234`](https://github.com/ray-project/ray/blob/7c61b6667574f3d017d5d6fb17ed84183253af35/python/ray/serve/_private/broker.py#L234) TMO101 redis.Redis without socket_timeout can block forever (redis-py < 8)
- [`python/ray/util/check_open_ports.py:63`](https://github.com/ray-project/ray/blob/7c61b6667574f3d017d5d6fb17ed84183253af35/python/ray/util/check_open_ports.py#L63) TMO501 urllib.request.urlopen without timeout can block forever
- [`release/nightly_tests/stress_tests/test_state_api_with_other_tests.py:51`](https://github.com/ray-project/ray/blob/7c61b6667574f3d017d5d6fb17ed84183253af35/release/nightly_tests/stress_tests/test_state_api_with_other_tests.py#L51) TMO501 urllib.request.urlretrieve has no timeout argument and can block forever

## run-llama/llama_index

- [`llama-index-integrations/readers/llama-index-readers-joplin/llama_index/readers/joplin/base.py:87`](https://github.com/run-llama/llama_index/blob/84453fa82764fb8053e4ab9e32d68be486f1230d/llama-index-integrations/readers/llama-index-readers-joplin/llama_index/readers/joplin/base.py#L87) TMO501 urllib.request.urlopen without timeout can block forever
- [`llama-index-integrations/readers/llama-index-readers-joplin/llama_index/readers/joplin/base.py:110`](https://github.com/run-llama/llama_index/blob/84453fa82764fb8053e4ab9e32d68be486f1230d/llama-index-integrations/readers/llama-index-readers-joplin/llama_index/readers/joplin/base.py#L110) TMO501 urllib.request.urlopen without timeout can block forever
- [`llama-index-integrations/readers/llama-index-readers-joplin/llama_index/readers/joplin/base.py:116`](https://github.com/run-llama/llama_index/blob/84453fa82764fb8053e4ab9e32d68be486f1230d/llama-index-integrations/readers/llama-index-readers-joplin/llama_index/readers/joplin/base.py#L116) TMO501 urllib.request.urlopen without timeout can block forever
- [`llama-index-integrations/readers/llama-index-readers-remote/llama_index/readers/remote/base.py:74`](https://github.com/run-llama/llama_index/blob/84453fa82764fb8053e4ab9e32d68be486f1230d/llama-index-integrations/readers/llama-index-readers-remote/llama_index/readers/remote/base.py#L74) TMO501 urllib.request.urlopen without timeout can block forever
- [`llama-index-integrations/readers/llama-index-readers-stripe-docs/llama_index/readers/stripe_docs/base.py:33`](https://github.com/run-llama/llama_index/blob/84453fa82764fb8053e4ab9e32d68be486f1230d/llama-index-integrations/readers/llama-index-readers-stripe-docs/llama_index/readers/stripe_docs/base.py#L33) TMO501 urllib.request.urlopen without timeout can block forever
- [`llama-index-integrations/retrievers/llama-index-retrievers-galaxia/llama_index/retrievers/galaxia/base.py:66`](https://github.com/run-llama/llama_index/blob/84453fa82764fb8053e4ab9e32d68be486f1230d/llama-index-integrations/retrievers/llama-index-retrievers-galaxia/llama_index/retrievers/galaxia/base.py#L66) TMO501 http.client.HTTPSConnection without timeout can block forever

## langchain-ai/langgraph

- [`libs/cli/langgraph_cli/analytics.py:78`](https://github.com/langchain-ai/langgraph/blob/5069018864d5f07dd862dce5deceed63de5523da/libs/cli/langgraph_cli/analytics.py#L78) TMO501 urllib.request.urlopen without timeout can block forever
- [`libs/cli/langgraph_cli/templates.py:104`](https://github.com/langchain-ai/langgraph/blob/5069018864d5f07dd862dce5deceed63de5523da/libs/cli/langgraph_cli/templates.py#L104) TMO501 urllib.request.urlopen without timeout can block forever

## celery/kombu

- [`t/integration/test_redis.py:119`](https://github.com/celery/kombu/blob/93f1a752d7d50ea26e850473edd560479a3fdfb9/t/integration/test_redis.py#L119) TMO101 redis.Redis without socket_timeout can block forever (redis-py < 8)
- [`t/integration/test_redis.py:257`](https://github.com/celery/kombu/blob/93f1a752d7d50ea26e850473edd560479a3fdfb9/t/integration/test_redis.py#L257) TMO101 redis.Redis without socket_timeout can block forever (redis-py < 8)
- [`t/integration/test_redis.py:1461`](https://github.com/celery/kombu/blob/93f1a752d7d50ea26e850473edd560479a3fdfb9/t/integration/test_redis.py#L1461) TMO501 socket.create_connection without timeout can block forever
- [`t/integration/test_redis_unacked.py:67`](https://github.com/celery/kombu/blob/93f1a752d7d50ea26e850473edd560479a3fdfb9/t/integration/test_redis_unacked.py#L67) TMO101 redis.Redis without socket_timeout can block forever (redis-py < 8)
- [`t/integration/test_redis_unacked.py:519`](https://github.com/celery/kombu/blob/93f1a752d7d50ea26e850473edd560479a3fdfb9/t/integration/test_redis_unacked.py#L519) TMO101 redis.Redis without socket_timeout can block forever (redis-py < 8)
- [`t/integration/test_redis_unacked.py:797`](https://github.com/celery/kombu/blob/93f1a752d7d50ea26e850473edd560479a3fdfb9/t/integration/test_redis_unacked.py#L797) TMO101 redis.Redis without socket_timeout can block forever (redis-py < 8)

## celery/celery

- [`t/integration/test_connection_recovery.py:82`](https://github.com/celery/celery/blob/a81ddb86eb84ee395cc776ee18caa4b226ffcfc5/t/integration/test_connection_recovery.py#L82) TMO501 socket.create_connection without timeout can block forever

## home-assistant/core

- [`homeassistant/components/rtorrent/sensor.py:108`](https://github.com/home-assistant/core/blob/373c94d9fb359549ceb48682f9a2d7804762b8bc/homeassistant/components/rtorrent/sensor.py#L108) TMO501 xmlrpc.client.ServerProxy has no timeout argument and can block forever
- [`homeassistant/components/supervisord/sensor.py:40`](https://github.com/home-assistant/core/blob/373c94d9fb359549ceb48682f9a2d7804762b8bc/homeassistant/components/supervisord/sensor.py#L40) TMO501 xmlrpc.client.ServerProxy has no timeout argument and can block forever
- [`homeassistant/components/xiaomi/camera.py:109`](https://github.com/home-assistant/core/blob/373c94d9fb359549ceb48682f9a2d7804762b8bc/homeassistant/components/xiaomi/camera.py#L109) TMO501 ftplib.FTP without timeout can block forever

## saltstack/salt

- [`salt/modules/aptpkg.py:132`](https://github.com/saltstack/salt/blob/e25996f4fcc9b9639e6f518d04921b687a4d336e/salt/modules/aptpkg.py#L132) TMO501 urllib.request.urlopen without timeout can block forever
- [`salt/modules/artifactory.py:504`](https://github.com/saltstack/salt/blob/e25996f4fcc9b9639e6f518d04921b687a4d336e/salt/modules/artifactory.py#L504) TMO501 urllib.request.urlopen without timeout can block forever
- [`salt/modules/artifactory.py:574`](https://github.com/saltstack/salt/blob/e25996f4fcc9b9639e6f518d04921b687a4d336e/salt/modules/artifactory.py#L574) TMO501 urllib.request.urlopen without timeout can block forever
- [`salt/modules/artifactory.py:649`](https://github.com/saltstack/salt/blob/e25996f4fcc9b9639e6f518d04921b687a4d336e/salt/modules/artifactory.py#L649) TMO501 urllib.request.urlopen without timeout can block forever
- [`salt/modules/artifactory.py:701`](https://github.com/saltstack/salt/blob/e25996f4fcc9b9639e6f518d04921b687a4d336e/salt/modules/artifactory.py#L701) TMO501 urllib.request.urlopen without timeout can block forever
- [`salt/modules/artifactory.py:736`](https://github.com/saltstack/salt/blob/e25996f4fcc9b9639e6f518d04921b687a4d336e/salt/modules/artifactory.py#L736) TMO501 urllib.request.urlopen without timeout can block forever
- [`salt/returners/highstate_return.py:471`](https://github.com/saltstack/salt/blob/e25996f4fcc9b9639e6f518d04921b687a4d336e/salt/returners/highstate_return.py#L471) TMO501 smtplib.SMTP without timeout can block forever
- [`salt/returners/postgres.py:230`](https://github.com/saltstack/salt/blob/e25996f4fcc9b9639e6f518d04921b687a4d336e/salt/returners/postgres.py#L230) TMO202 psycopg2.connect without connect_timeout can block forever while connecting
- [`salt/returners/postgres_local_cache.py:175`](https://github.com/saltstack/salt/blob/e25996f4fcc9b9639e6f518d04921b687a4d336e/salt/returners/postgres_local_cache.py#L175) TMO202 psycopg2.connect without connect_timeout can block forever while connecting
- [`salt/runners/manage.py:806`](https://github.com/saltstack/salt/blob/e25996f4fcc9b9639e6f518d04921b687a4d336e/salt/runners/manage.py#L806) TMO501 urllib.request.urlopen without timeout can block forever
- [`salt/tops/cobbler.py:47`](https://github.com/saltstack/salt/blob/e25996f4fcc9b9639e6f518d04921b687a4d336e/salt/tops/cobbler.py#L47) TMO501 xmlrpc.client.Server has no timeout argument and can block forever
- [`salt/utils/http.py:558`](https://github.com/saltstack/salt/blob/e25996f4fcc9b9639e6f518d04921b687a4d336e/salt/utils/http.py#L558) TMO501 urllib.request.build_opener.open without timeout can block forever
- [`salt/utils/smtp.py:101`](https://github.com/saltstack/salt/blob/e25996f4fcc9b9639e6f518d04921b687a4d336e/salt/utils/smtp.py#L101) TMO501 smtplib.SMTP without timeout can block forever
- [`salt/utils/virt.py:35`](https://github.com/saltstack/salt/blob/e25996f4fcc9b9639e6f518d04921b687a4d336e/salt/utils/virt.py#L35) TMO501 urllib.request.urlopen without timeout can block forever

## ansible-collections/community.general

- [`plugins/callback/mail.py:126`](https://github.com/ansible-collections/community.general/blob/8427b628b71fea72c784b67b42d3056aefa4d4bc/plugins/callback/mail.py#L126) TMO501 smtplib.SMTP without timeout can block forever
- [`plugins/inventory/cobbler.py:285`](https://github.com/ansible-collections/community.general/blob/8427b628b71fea72c784b67b42d3056aefa4d4bc/plugins/inventory/cobbler.py#L285) TMO501 xmlrpc.client.Server has no timeout argument and can block forever
- [`plugins/inventory/xen_orchestra.py:158`](https://github.com/ansible-collections/community.general/blob/8427b628b71fea72c784b67b42d3056aefa4d4bc/plugins/inventory/xen_orchestra.py#L158) TMO404 websocket.create_connection without timeout can block forever
- [`plugins/modules/cobbler_sync.py:115`](https://github.com/ansible-collections/community.general/blob/8427b628b71fea72c784b67b42d3056aefa4d4bc/plugins/modules/cobbler_sync.py#L115) TMO501 xmlrpc.client.ServerProxy has no timeout argument and can block forever
- [`plugins/modules/cobbler_system.py:236`](https://github.com/ansible-collections/community.general/blob/8427b628b71fea72c784b67b42d3056aefa4d4bc/plugins/modules/cobbler_system.py#L236) TMO501 xmlrpc.client.ServerProxy has no timeout argument and can block forever

## frappe/frappe

- [`.github/helper/roulette.py:94`](https://github.com/frappe/frappe/blob/a2ee06c498faeb71cebcb1ffd16c7b6ca69cd9a5/.github/helper/roulette.py#L94) TMO501 urllib.request.urlopen without timeout can block forever

## paperless-ngx/paperless-ngx

- [`src/paperless_mail/mail.py:465`](https://github.com/paperless-ngx/paperless-ngx/blob/63f3258b67a5eaebe405d8bbefd3f1ecdda133d5/src/paperless_mail/mail.py#L465) TMO501 socket.create_connection without timeout can block forever

## zulip/zulip

- [`tools/droplets/create.py:48`](https://github.com/zulip/zulip/blob/f1ccab18986b911ad941f1c5567c33e926e014ae/tools/droplets/create.py#L48) TMO501 urllib.request.urlopen without timeout can block forever
- [`tools/droplets/create.py:62`](https://github.com/zulip/zulip/blob/f1ccab18986b911ad941f1c5567c33e926e014ae/tools/droplets/create.py#L62) TMO501 urllib.request.urlopen without timeout can block forever
- [`tools/droplets/create.py:81`](https://github.com/zulip/zulip/blob/f1ccab18986b911ad941f1c5567c33e926e014ae/tools/droplets/create.py#L81) TMO501 urllib.request.urlopen without timeout can block forever
- [`zerver/management/commands/email_mirror.py:61`](https://github.com/zulip/zulip/blob/f1ccab18986b911ad941f1c5567c33e926e014ae/zerver/management/commands/email_mirror.py#L61) TMO501 imaplib.IMAP4_SSL without timeout can block forever

## crewAIInc/crewAI

- [`lib/crewai-tools/src/crewai_tools/tools/arxiv_paper_tool/arxiv_paper_tool.py:190`](https://github.com/crewAIInc/crewAI/blob/7122963e4f05905a6c9581f8669830f362b4c5a6/lib/crewai-tools/src/crewai_tools/tools/arxiv_paper_tool/arxiv_paper_tool.py#L190) TMO501 urllib.request.urlretrieve has no timeout argument and can block forever
- [`lib/devtools/src/crewai_devtools/cli.py:1748`](https://github.com/crewAIInc/crewAI/blob/7122963e4f05905a6c9581f8669830f362b4c5a6/lib/devtools/src/crewai_devtools/cli.py#L1748) TMO501 urllib.request.urlopen without timeout can block forever

## chroma-core/chroma

- [`bin/rust_python_compat_test.py:31`](https://github.com/chroma-core/chroma/blob/de23e66316caa9edbc571427c9d9e617a8abf458/bin/rust_python_compat_test.py#L31) TMO501 urllib.request.urlopen without timeout can block forever
- [`clients/js/transform-openapi.py:14`](https://github.com/chroma-core/chroma/blob/de23e66316caa9edbc571427c9d9e617a8abf458/clients/js/transform-openapi.py#L14) TMO501 urllib.request.urlopen without timeout can block forever

## feast-dev/feast

- [`sdk/python/feast/infra/online_stores/mysql_online_store/mysql.py:51`](https://github.com/feast-dev/feast/blob/9fecb8b0aa6866b78e7ab542c3690099609b300c/sdk/python/feast/infra/online_stores/mysql_online_store/mysql.py#L51) TMO203 pymysql.connect without read_timeout can block forever

## great-expectations/great_expectations

- [`contrib/experimental/great_expectations_experimental/expectations/expect_column_values_to_be_valid_github_username.py:27`](https://github.com/great-expectations/great_expectations/blob/8af0e83b93a538f6a7e6438efdaa892ad2fb4f00/contrib/experimental/great_expectations_experimental/expectations/expect_column_values_to_be_valid_github_username.py#L27) TMO501 urllib.request.urlopen without timeout can block forever
- [`contrib/experimental/great_expectations_experimental/expectations/expect_column_values_to_be_valid_iata_code.py:29`](https://github.com/great-expectations/great_expectations/blob/8af0e83b93a538f6a7e6438efdaa892ad2fb4f00/contrib/experimental/great_expectations_experimental/expectations/expect_column_values_to_be_valid_iata_code.py#L29) TMO501 urllib.request.urlopen without timeout can block forever
- [`contrib/great_expectations_semantic_types_expectations/great_expectations_semantic_types_expectations/expectations/expect_column_values_url_has_got_valid_cert.py:24`](https://github.com/great-expectations/great_expectations/blob/8af0e83b93a538f6a7e6438efdaa892ad2fb4f00/contrib/great_expectations_semantic_types_expectations/great_expectations_semantic_types_expectations/expectations/expect_column_values_url_has_got_valid_cert.py#L24) TMO501 socket.create_connection without timeout can block forever
- [`contrib/great_expectations_semantic_types_expectations/great_expectations_semantic_types_expectations/expectations/expect_column_values_url_hostname_match_with_cert.py:21`](https://github.com/great-expectations/great_expectations/blob/8af0e83b93a538f6a7e6438efdaa892ad2fb4f00/contrib/great_expectations_semantic_types_expectations/great_expectations_semantic_types_expectations/expectations/expect_column_values_url_hostname_match_with_cert.py#L21) TMO501 socket.create_connection without timeout can block forever
- [`contrib/great_expectations_semantic_types_expectations/great_expectations_semantic_types_expectations/expectations/expect_column_values_url_is_available.py:19`](https://github.com/great-expectations/great_expectations/blob/8af0e83b93a538f6a7e6438efdaa892ad2fb4f00/contrib/great_expectations_semantic_types_expectations/great_expectations_semantic_types_expectations/expectations/expect_column_values_url_is_available.py#L19) TMO501 urllib.request.urlopen without timeout can block forever
- [`great_expectations/checkpoint/actions.py:913`](https://github.com/great-expectations/great_expectations/blob/8af0e83b93a538f6a7e6438efdaa892ad2fb4f00/great_expectations/checkpoint/actions.py#L913) TMO501 smtplib.SMTP_SSL without timeout can block forever
- [`great_expectations/checkpoint/actions.py:915`](https://github.com/great-expectations/great_expectations/blob/8af0e83b93a538f6a7e6438efdaa892ad2fb4f00/great_expectations/checkpoint/actions.py#L915) TMO501 smtplib.SMTP without timeout can block forever
- [`great_expectations/checkpoint/actions.py:920`](https://github.com/great-expectations/great_expectations/blob/8af0e83b93a538f6a7e6438efdaa892ad2fb4f00/great_expectations/checkpoint/actions.py#L920) TMO501 smtplib.SMTP without timeout can block forever

## vllm-project/vllm

- [`setup.py:547`](https://github.com/vllm-project/vllm/blob/f3068dd7bc7eb2628c27b719caae32db0ee792d3/setup.py#L547) TMO501 urllib.request.urlopen without timeout can block forever
- [`setup.py:566`](https://github.com/vllm-project/vllm/blob/f3068dd7bc7eb2628c27b719caae32db0ee792d3/setup.py#L566) TMO501 urllib.request.urlopen without timeout can block forever
- [`setup.py:583`](https://github.com/vllm-project/vllm/blob/f3068dd7bc7eb2628c27b719caae32db0ee792d3/setup.py#L583) TMO501 urllib.request.urlopen without timeout can block forever
- [`setup.py:678`](https://github.com/vllm-project/vllm/blob/f3068dd7bc7eb2628c27b719caae32db0ee792d3/setup.py#L678) TMO501 urllib.request.urlopen without timeout can block forever
- [`setup.py:817`](https://github.com/vllm-project/vllm/blob/f3068dd7bc7eb2628c27b719caae32db0ee792d3/setup.py#L817) TMO501 urllib.request.urlopen without timeout can block forever
- [`setup.py:1107`](https://github.com/vllm-project/vllm/blob/f3068dd7bc7eb2628c27b719caae32db0ee792d3/setup.py#L1107) TMO501 urllib.request.urlretrieve has no timeout argument and can block forever
- [`tools/install_nixl_from_source_ubuntu.py:27`](https://github.com/vllm-project/vllm/blob/f3068dd7bc7eb2628c27b719caae32db0ee792d3/tools/install_nixl_from_source_ubuntu.py#L27) TMO501 urllib.request.urlopen without timeout can block forever

## sgl-project/sglang

- [`python/sglang/utils.py:179`](https://github.com/sgl-project/sglang/blob/b65e8aa8d5a5ceb0d5c90a77297426ab99fec147/python/sglang/utils.py#L179) TMO501 urllib.request.urlopen without timeout can block forever
- [`python/sglang/utils.py:181`](https://github.com/sgl-project/sglang/blob/b65e8aa8d5a5ceb0d5c90a77297426ab99fec147/python/sglang/utils.py#L181) TMO501 urllib.request.urlopen without timeout can block forever
