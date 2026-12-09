"""以預先準備的輸入實際執行最終版主程式，存下畫面（含輸入）供報告截圖。
用法：python demo_final.py 程式資料夾 輸出資料夾
"""
import builtins, contextlib, io, os, sys
prog_dir, out_dir = sys.argv[1], sys.argv[2]
sys.argv = [sys.argv[0], prog_dir]
import test_final  # 共用：複製程式、建立範例資料、固定今天為 2026-12-09

p = test_final.Program()
# 加一筆「今天補課」的預約，用來展示點名
p.dm.add_record("absences.csv", {"absence_id": "AB013", "student_id": "S015", "course_id": "C001",
                                 "lesson_date": "2026-11-23", "lesson_id": "L001", "reason": "生病", "status": "booked"})
p.dm.add_record("bookings.csv", {"booking_id": "B011", "student_id": "S015", "absence_id": "AB013",
                                 "makeup_date": "2026-12-09", "makeup_time": "18:00", "status": "booked"})
main = p.m["main"]
SCRIPTS = [(n, a.split("|")) for n, a in [
    ("s1_absence", "1|A001|a123|3|4|1|2026-12-02|身體不適|0|0"),
    ("s2_teacher", os.environ.get("S2", "1|T002|t123|1|1|7|Unit 5 現在完成式|國二英文_U5_1125|Unit 5 學習單|單字小考|習作 p.30～33|Unit 5 課文|4|0|0")),
    ("s3_booking", os.environ.get("S3", "1|A001|a123|6|1|1|1|18:00|Y|0|0|0")),
    ("s4_capacity", "1|A001|a123|6|3|4|0|0|0"),
    ("s5_attend", "1|A001|a123|7|1|1|0|0"),
    ("s6_pending", "1|A001|a123|5|0|0"),
    ("s7_report", "1|A001|a123|10|1|2|0|0|0"),
    ("s8_settings", "1|A001|a123|11|0|0|0"),
]]
os.makedirs(out_dir, exist_ok=True)
for name, answers in SCRIPTS:
    it = iter(answers); buf = io.StringIO()
    def fake(prompt=""):
        a = next(it); buf.write(prompt + "\x01" + a + "\x02\n"); return a
    builtins.input = fake
    p.m["login"].getpass.getpass = fake
    with contextlib.redirect_stdout(buf):
        try:
            main.main()
        except StopIteration:
            pass
    raw = buf.getvalue()
    open(f"{out_dir}/{name}.raw", "w", encoding="utf-8").write(raw)
    open(f"{out_dir}/{name}.txt", "w", encoding="utf-8").write(raw.replace("\x01", "").replace("\x02", ""))
print("done")
