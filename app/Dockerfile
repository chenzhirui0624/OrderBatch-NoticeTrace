FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1 PYTHONUTF8=1 HOME=/tmp
WORKDIR /opt/orderbatch/app
COPY run.py planner.py server.py ./
COPY ui/ ui/
COPY samples/ samples/
COPY OrderBatch/orderbatch/ OrderBatch/orderbatch/
COPY NoticeTrace/src/noticetrace/ NoticeTrace/src/noticetrace/
COPY NoticeTrace/examples/archive/ NoticeTrace/examples/archive/
COPY NoticeTrace/examples/news/ NoticeTrace/examples/news/
COPY NoticeTrace/examples/passages/starter_*.csv NoticeTrace/examples/passages/
COPY NoticeTrace/examples/passages/NOTICE.txt NoticeTrace/examples/passages/
COPY NoticeTrace/LICENSE.txt NoticeTrace/THIRD_PARTY.txt NoticeTrace/
RUN chmod -R a+rX /opt/orderbatch/app
USER 65532:65532
EXPOSE 8765
HEALTHCHECK --interval=30s --timeout=4s --start-period=10s --retries=3 CMD ["python","-c","import urllib.request; urllib.request.urlopen('http://127.0.0.1:8765/api/health',timeout=2).close()"]
ENTRYPOINT ["python","-s","-B","-u","run.py"]
CMD ["serve","--container"]
