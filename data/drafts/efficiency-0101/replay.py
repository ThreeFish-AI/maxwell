"""拿最近 10 件倒推新流程要多久：点头到来问合不合，分钟。是估的，没实测。"""
import statistics as st
PR = {'site-leftovers':144,'arsenal':137,'work-report':124,'viral-style-2':97,'render-reuse':60,'render-speed':11,'s01-own-voice':84,'render-tail':45,'s01-own-voice-en':160,'viral-kit':43}  # act.txt：点头到开 PR
MAIN = {'render-reuse','s01-own-voice','viral-kit','arsenal'}  # 有主线必改、要打回的，我自己归的
CUT = .26  # 不等 CI 9% + 本机测试减半 8.5% + 文档减半 3.5% + 扫描减半 2% + 读规矩减半 2%，约 25%
t = sorted((round(2 + m*(1-CUT) + 15 + 20*(n in MAIN) + 3), n) for n, m in PR.items())  # 派活 2，看 15，改 20，来问 3
print(t); print('中位', st.median(x for x, _ in t), '分，90 分钟以内', sum(x <= 90 for x, _ in t), '件')
