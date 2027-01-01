两处复现我跑过了，都对。再改一行：gate_regression.py 里 `("ROWRC=<0|1>", '"$GL_ROWRC"')` 换成 `("ROWRC=<0|1>", 'ROWRC="$GL_ROWRC"')`。现在把 `ROWRC=` 丢了，SR-04 一跑就报 ROWRC: unbound variable，全套回归里它的用例全停在 ABORT，脚本退出码还是 0，所以没人看见。
改完跑 extract、build-fixtures、run --only SR-04，干净夹具那四行该是 PASS。PR 正文第 1 条「提醒」和提交数一起对齐，G3 那格把「全量回归未跑」改成跑过的结果。推完报完成，不用等 CI。
