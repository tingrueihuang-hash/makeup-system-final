"""補習班預約補課系統（最終版本）測試程式
不修改原程式，只從外部呼叫。每個測試都會把程式複製到暫存資料夾、
寫入一份虛構的範例資料，並把「今天」固定為 2026-12-09（星期三），結果可重現，也不會改到原本的資料。

用法：在本檔所在資料夾執行
    python test_final.py ..        （.. 為程式所在資料夾）
"""
import builtins, contextlib, csv, getpass, importlib, io, json, os, shutil, sys, tempfile, unittest
from datetime import date

PROGRAM_DIR = os.path.abspath(sys.argv.pop(1) if len(sys.argv) > 1 else "..")
TODAY = date(2026, 12, 9)  # 星期三
MODULES = ["data_manager", "security", "settings", "login", "course", "booking", "administration", "teacher", "report", "main"]


def fake_today(day):
    return type("FakeDate", (date,), {"today": classmethod(lambda cls: day)})


def write_csv(path, header, rows):
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f); w.writerow(header); w.writerows(rows)


NAMES = ["陳小明", "林小華", "張小美", "李小安", "王小婷", "黃小宇", "吳小涵", "劉小晴",
         "蔡小翔", "楊小芸", "許小傑", "鄭小萱", "謝小豪", "郭小妤", "周小凱"]


def make_demo_data(d):
    """虛構的範例資料（最終版資料格式）。"""
    os.makedirs(d, exist_ok=True)
    write_csv(f"{d}/users.csv", ["user_id", "password", "role"],
              [["A001", "a123", "admin"], ["T001", "t123", "teacher"], ["T002", "t123", "teacher"]])
    write_csv(f"{d}/students.csv", ["student_id", "name", "class_name"],
              [[f"S{i:03d}", n, "國三A班" if i == 4 else "國二A班"] for i, n in enumerate(NAMES, 1)])
    write_csv(f"{d}/courses.csv", ["course_id", "subject", "class_name", "teacher_id", "weekday", "start_time", "status"],
              [["C001", "數學", "國二A班", "T001", "星期一", "19:00", "active"],
               ["C002", "英文", "國二A班", "T002", "星期三", "19:00", "active"],
               ["C003", "理化", "國二A班", "T001", "星期六", "10:00", "active"],
               ["C004", "數學", "國三A班", "T001", "星期五", "19:00", "active"],
               ["C005", "作文", "國二A班", "T002", "星期四", "19:00", "stopped"]])
    enroll = []
    for i in range(1, 16):
        sid = f"S{i:03d}"
        if i == 4:
            enroll += [[sid, "C004"], [sid, "C002"]]          # 跨班選課：國三學生也修國二英文
        else:
            enroll += [[sid, c] for c in ("C001", "C002", "C003", "C005")]
    write_csv(f"{d}/enrollments.csv", ["student_id", "course_id"], enroll)
    write_csv(f"{d}/lessons.csv", ["lesson_id", "course_id", "lesson_date", "content", "video_name",
                                   "worksheet", "exam", "homework", "next_exam"],
              [["L001", "C001", "2026-11-23", "第三章 3-1～3-2 一元二次方程式", "國二數學_3-1_1123", "講義 3-1",
                "3-1 小考", "講義 p.20～25", "3-2"],
               ["L002", "C003", "2026-11-28", "第四章 4-1 功與能", "國二理化_4-1_1128", "練習卷 4-1", "無", "無", "4-1"]])
    absences = [["AB001", "S003", "C001", "2026-11-23", "L001", "生病", "pending"],
                ["AB002", "S003", "C002", "2026-11-25", "", "學校活動", "pending"]]
    bookings = []
    # 12/12（六）14:00 已有 10 人預約，用來測試額滿
    for k, i in enumerate(range(5, 15), start=3):
        absences.append([f"AB{k:03d}", f"S{i:03d}", "C003", "2026-11-28", "L002", "家庭因素", "booked"])
        bookings.append([f"B{k - 2:03d}", f"S{i:03d}", f"AB{k:03d}", "2026-12-12", "14:00", "booked"])
    write_csv(f"{d}/absences.csv", ["absence_id", "student_id", "course_id", "lesson_date", "lesson_id",
                                    "reason", "status"], absences)
    write_csv(f"{d}/bookings.csv", ["booking_id", "student_id", "absence_id", "makeup_date",
                                    "makeup_time", "status"], bookings)
    with open(f"{d}/settings.json", "w", encoding="utf-8") as f:
        json.dump({"weekday_slots": ["18:00"], "weekend_slots": ["09:00", "14:00", "18:00"], "max_capacity": 10,
                   "booking_months": 2, "require_lesson_record": True, "special_dates": {}}, f, ensure_ascii=False)


class Program:
    """把程式複製到暫存資料夾、建立範例資料並載入模組。"""
    def __init__(self, today=TODAY):
        self.tmp = tempfile.mkdtemp()
        self.dir = os.path.join(self.tmp, "app")
        shutil.copytree(PROGRAM_DIR, self.dir, ignore=shutil.ignore_patterns(
            "data", "data_backup", "reports", "__pycache__", "*.docx", "*.txt", "tests", ".git"))
        make_demo_data(os.path.join(self.dir, "data"))
        for name in MODULES:
            sys.modules.pop(name, None)
        sys.path.insert(0, self.dir)
        with contextlib.redirect_stdout(io.StringIO()):
            self.m = {n: importlib.import_module(n) for n in MODULES}
            self.dm = self.m["data_manager"]
            self.dm.ensure_data_files()          # 第一次讀取會把明碼密碼升級為加密
        sys.path.remove(self.dir)
        self.set_today(today)

    def set_today(self, day):
        for mod in self.m.values():
            if hasattr(mod, "date"):
                mod.date = fake_today(day)

    def run(self, func, answers, *args):
        """以預先準備的輸入執行互動式函式，回傳畫面輸出。"""
        it = iter(answers); out = io.StringIO()
        def fake(prompt=""):
            out.write(prompt); return next(it)
        old_i, old_g = builtins.input, getpass.getpass
        builtins.input, getpass.getpass = fake, fake
        try:
            with contextlib.redirect_stdout(out):
                try:
                    func(*args)
                except StopIteration:
                    pass
        finally:
            builtins.input, getpass.getpass = old_i, old_g
        return out.getvalue()

    def quiet(self, func, *args):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            result = func(*args)
        return result, out.getvalue()

    def rows(self, name):
        return self.dm.read_data(name)

    def absence(self, aid):
        return self.dm.get_record("absences.csv", "absence_id", aid)

    def setting(self, **kw):
        s = self.m["settings"].load_settings(); s.update(kw); self.m["settings"].save_settings(s)

    def close(self):
        shutil.rmtree(self.tmp)


class FinalTest(unittest.TestCase):
    def setUp(self):
        self.p = Program()
        self.bk = self.p.m["booking"]; self.ad = self.p.m["administration"]; self.te = self.p.m["teacher"]

    def tearDown(self):
        self.p.close()

    # ---------- 帳號與安全 ----------
    def test_t01_login_and_hashed_password(self):
        a = self.p.m["login"].authenticate
        self.assertEqual(a("A001", "a123")["role"], "admin")
        self.assertEqual(a("T001", "t123")["role"], "teacher")
        self.assertIsNone(a("A001", "wrong"))
        stored = [u["password"] for u in self.p.rows("users.csv")]
        self.assertTrue(all(s.startswith("pbkdf2$") for s in stored))       # 不再存明碼
        self.assertNotIn("a123", "".join(stored))

    def test_t02_lock_after_five_failures(self):
        out = self.p.run(self.p.m["login"].login, ["A001", "x"] * 5)
        self.assertIn("已連續錯誤 5 次", out)

    # ---------- 課程、選課、請假 ----------
    def test_t03_absence_weekday_mismatch(self):
        course = self.p.dm.get_record("courses.csv", "course_id", "C001")   # 星期一
        ok, out = self.p.quiet(self.ad.validate_lesson_date, course, "2026-12-09")
        self.assertFalse(ok); self.assertIn("請假日期與課程星期不符合", out)

    def test_t04_register_absence_enrolled_only(self):
        # 李小安（S004，國三）：只列出他有選修且開課中的 C004、C002（跨班），不含已停課的 C005
        out = self.p.run(self.ad.register_absence, ["4", "1", "2026-12-02", "身體不適"])
        self.assertIn("國三A班 數學", out); self.assertIn("國二A班 英文", out); self.assertNotIn("作文", out)
        self.assertIn("學生請假登記成功", out)
        new = [r for r in self.p.rows("absences.csv") if r["student_id"] == "S004"][0]
        self.assertEqual((new["absence_id"], new["course_id"], new["status"]), ("AB013", "C002", "pending"))
        out = self.p.run(self.ad.register_absence, ["4", "1", "2026-12-02", "身體不適"])
        self.assertIn("已經有請假紀錄", out)

    def test_t05_stopped_course_hidden(self):
        out = self.p.run(self.ad.register_absence, ["1", "0"])
        self.assertIn("數學", out); self.assertNotIn("作文", out)

    # ---------- 補課預約規則 ----------
    def test_t06_require_lesson_record_setting(self):
        ok, out = self.p.quiet(self.bk.create_booking, self.p.absence("AB002"), "2026-12-14", "18:00")
        self.assertFalse(ok); self.assertIn("教師尚未登記", out)
        self.p.setting(require_lesson_record=False)                          # 在系統設定中關閉限制
        ok, _ = self.p.quiet(self.bk.create_booking, self.p.absence("AB002"), "2026-12-14", "18:00")
        self.assertTrue(ok)

    def test_t07_date_rules(self):
        ab = self.p.absence("AB001")
        ok, out = self.p.quiet(self.bk.create_booking, ab, "2026-12-08", "18:00")   # 昨天
        self.assertFalse(ok); self.assertIn("個月內", out)
        ok, out = self.p.quiet(self.bk.create_booking, ab, "2027-03-01", "18:00")   # 超過兩個月
        self.assertFalse(ok); self.assertIn("個月內", out)

    def test_t08_makeup_after_absence_date(self):
        out = self.p.run(self.ad.register_absence, ["4", "1", "2026-12-16", "家庭旅遊"])   # 未來的請假
        aid = [r for r in self.p.rows("absences.csv") if r["student_id"] == "S004"][0]["absence_id"]
        self.p.setting(require_lesson_record=False)
        ok, out = self.p.quiet(self.bk.create_booking, self.p.absence(aid), "2026-12-14", "18:00")
        self.assertFalse(ok); self.assertIn("必須晚於請假日期", out)

    def test_t09_invalid_slot(self):
        ok, out = self.p.quiet(self.bk.create_booking, self.p.absence("AB001"), "2026-12-10", "09:00")
        self.assertFalse(ok); self.assertIn("沒有這個補課時段", out)

    def test_t10_full_slot(self):
        self.assertEqual(self.bk.get_remaining_capacity("2026-12-12", "14:00"), 0)
        ok, out = self.p.quiet(self.bk.create_booking, self.p.absence("AB001"), "2026-12-12", "14:00")
        self.assertFalse(ok); self.assertIn("額滿", out)

    def test_t11_capacity_setting(self):
        self.p.setting(max_capacity=12)                                       # 調整人數上限
        self.assertEqual(self.bk.get_remaining_capacity("2026-12-12", "14:00"), 2)
        ok, _ = self.p.quiet(self.bk.create_booking, self.p.absence("AB001"), "2026-12-12", "14:00")
        self.assertTrue(ok)

    def test_t12_special_date_closed(self):
        self.p.setting(special_dates={"2026-12-26": {"slots": [], "capacity": 0, "note": "停課"}})
        self.assertEqual(self.bk.get_available_slots("2026-12-26"), [])
        ok, _ = self.p.quiet(self.bk.create_booking, self.p.absence("AB001"), "2026-12-26", "09:00")
        self.assertFalse(ok)

    def test_t13_book_success(self):
        # 選第 1 筆待預約（張小美 數學）→ 第 1 個日期（今天 12/9）→ 18:00 → 確認
        out = self.p.run(self.bk.book_makeup, ["1", "1", "18:00", "Y"])
        self.assertIn("補課預約成功", out); self.assertIn("第三章 3-1～3-2", out)
        self.assertEqual(self.p.absence("AB001")["status"], "booked")
        b = [r for r in self.p.rows("bookings.csv") if r["absence_id"] == "AB001"][0]
        self.assertEqual((b["booking_id"], b["makeup_date"], b["makeup_time"]), ("B011", "2026-12-09", "18:00"))

    def test_t14_double_booking(self):
        self.p.quiet(self.bk.create_booking, self.p.absence("AB001"), "2026-12-10", "18:00")
        ok, out = self.p.quiet(self.bk.create_booking, self.p.absence("AB001"), "2026-12-11", "18:00")
        self.assertFalse(ok); self.assertIn("不能重複預約", out)

    def test_t15_cancel_booking(self):
        out = self.p.run(self.bk.cancel_booking, ["1", "Y"])
        self.assertIn("名額已釋出", out)
        self.assertEqual(self.bk.get_remaining_capacity("2026-12-12", "14:00"), 1)
        self.assertEqual(self.p.absence("AB003")["status"], "pending")

    # ---------- 點名、取消請假 ----------
    def test_t16_attendance(self):
        self.p.quiet(self.bk.create_booking, self.p.absence("AB001"), "2026-12-10", "18:00")
        out = self.p.run(self.ad.mark_attendance, ["1"])
        self.assertIn("尚未到補課日期", out)
        self.p.set_today(date(2026, 12, 10))
        out = self.p.run(self.ad.mark_attendance, ["1", "1"])
        self.assertIn("點名完成", out)
        self.assertEqual(self.p.absence("AB001")["status"], "completed")

    def test_t17_no_show(self):
        self.p.set_today(date(2026, 12, 12))
        out = self.p.run(self.ad.mark_attendance, ["1", "2", "Y"])
        self.assertIn("已標記為未到", out)
        self.assertEqual(self.bk.get_remaining_capacity("2026-12-12", "14:00"), 1)
        self.assertEqual(self.p.absence("AB003")["status"], "pending")

    def test_t18_cancel_absence(self):
        out = self.p.run(self.ad.cancel_absence, ["3", "Y"])     # 第 3 筆是已預約的 AB003
        self.assertIn("補課預約也已取消", out)
        self.assertEqual(self.p.absence("AB003")["status"], "cancelled")
        self.assertEqual(self.bk.get_remaining_capacity("2026-12-12", "14:00"), 1)

    # ---------- 教師端 ----------
    def test_t19_teacher_links_absence(self):
        lesson = {"lesson_id": "L003", "course_id": "C002", "lesson_date": "2026-11-25", "content": "Unit 5",
                  "video_name": "國二英文_U5_1125", "worksheet": "", "exam": "", "homework": "", "next_exam": ""}
        self.p.dm.add_record("lessons.csv", lesson)
        self.assertEqual(self.te.link_absences(lesson), 1)
        self.assertEqual(self.p.absence("AB002")["lesson_id"], "L003")
        ok, _ = self.p.quiet(self.bk.create_booking, self.p.absence("AB002"), "2026-12-14", "18:00")
        self.assertTrue(ok)

    def test_t20_teacher_courses(self):
        ids = [c["course_id"] for c in self.te.get_teacher_courses("T001")]
        self.assertEqual(ids, ["C001", "C003", "C004"])

    # ---------- 管理功能 ----------
    def test_t21_add_course_and_enroll_class(self):
        # 科目、班級、教師 1（T001）、星期二、時間、全班加入
        out = self.p.run(self.p.m["course"].add_course, ["自然", "國二A班", "1", "2", "19:00", "Y"])
        self.assertIn("課程新增成功", out)
        c = self.p.dm.get_record("courses.csv", "course_id", "C006")
        self.assertEqual((c["subject"], c["weekday"], c["status"]), ("自然", "星期二", "active"))
        self.assertEqual(len(self.p.dm.find_records("enrollments.csv", {"course_id": "C006"})), 14)

    def test_t22_delete_student_with_records_blocked(self):
        out = self.p.run(self.ad.delete_student, ["3"])          # 張小美有請假紀錄
        self.assertIn("不能刪除", out)
        self.assertIsNotNone(self.p.dm.get_record("students.csv", "student_id", "S003"))

    def test_t23_report_and_excel_export(self):
        rp = self.p.m["report"]
        self.p.set_today(date(2026, 12, 12))
        self.p.run(self.ad.mark_attendance, ["1", "1"])           # 1 人到場
        path, _ = self.p.quiet(rp.export_report)
        self.assertTrue(os.path.exists(path))
        if path.endswith(".xlsx"):
            from openpyxl import load_workbook
            wb = load_workbook(path)
            self.assertEqual(wb.sheetnames, ["總覽", "課程統計", "每月統計", "學生統計", "請假明細", "補課明細"])
            self.assertEqual(wb["請假明細"].max_row - 1, 12)        # 12 筆請假

    # ---------- 已知問題：記錄目前「系統允許」的行為 ----------
    def test_k01_order_not_enforced(self):
        lesson = {"lesson_id": "L003", "course_id": "C002", "lesson_date": "2026-11-25", "content": "Unit 5"}
        self.p.dm.add_record("lessons.csv", lesson); self.te.link_absences(lesson)
        ok, _ = self.p.quiet(self.bk.create_booking, self.p.absence("AB002"), "2026-12-14", "18:00")
        self.assertTrue(ok, "目前未檢查補課順序（已知問題）")

    def test_k02_same_slot_twice(self):
        lesson = {"lesson_id": "L003", "course_id": "C002", "lesson_date": "2026-11-25", "content": "Unit 5"}
        self.p.dm.add_record("lessons.csv", lesson); self.te.link_absences(lesson)
        ok1, _ = self.p.quiet(self.bk.create_booking, self.p.absence("AB001"), "2026-12-14", "18:00")
        ok2, _ = self.p.quiet(self.bk.create_booking, self.p.absence("AB002"), "2026-12-14", "18:00")
        self.assertTrue(ok1 and ok2, "目前未檢查同一學生同一時段（已知問題）")


if __name__ == "__main__":
    unittest.main(verbosity=2)
