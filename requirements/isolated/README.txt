Pakiety z roadmapy, które w najnowszej wersji wymuszają STARSZE wersje innych bibliotek.
Nie łącz ich z głównymi plikami: każdy instaluj w osobnym venv albo osobnym kontenerze.

mlflow-server.txt   mlflow wymaga gunicorn<27       -> kontener serwera MLflow
evidently.txt       evidently wymaga plotly<6       -> osobny kontener raportów dryfu
nixtla.txt          statsforecast wymaga pandas<3   -> osobny venv do nauki z książki Hyndmana (wersja Pythonic)

Usunięte całkiem:
firebase-admin      wymaga httpx==0.28.1  -> push przez FCM HTTP v1 API (google-auth + httpx)
weaviate-client     wymaga httpx<0.29     -> RAG na pgvector
