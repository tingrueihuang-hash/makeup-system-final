# -*- coding: utf-8 -*-

# ==========================================
# 統計報表模組（行政端）
# 總覽、各課程請假與補課、每月統計、學生統計，並可匯出 Excel
# ==========================================

import csv
import os
from datetime import date, datetime

import data_manager


REPORT_DIR = os.path.join(data_manager.BASE_DIR, "reports")

ABSENCE_STATUS = {
    "pending": "待預約",
    "booked": "已預約",
    "completed": "已完成",
    "cancelled": "已取消"
}

BOOKING_STATUS = {
    "booked": "已預約",
    "attended": "已到場",
    "no_show": "未到",
    "cancelled": "已取消"
}


# ==========================================
# 一、共用計算
# ==========================================

def percent(part, total):

    if total == 0:
        return "-"

    return f"{part / total * 100:.1f}%"


def load_all():

    return {
        "students": data_manager.read_data("students.csv"),
        "courses": [
            item for item in data_manager.read_data("courses.csv")
            if item.get("course_id")
        ],
        "enrollments": data_manager.read_data("enrollments.csv"),
        "lessons": data_manager.read_data("lessons.csv"),
        "absences": data_manager.read_data("absences.csv"),
        "bookings": data_manager.read_data("bookings.csv")
    }


def count_status(rows, status):

    return sum(1 for row in rows if row.get("status") == status)


# ==========================================
# 二、總覽
# ==========================================

def build_summary(data):

    absences = data["absences"]
    bookings = data["bookings"]

    valid = [item for item in absences if item.get("status") != "cancelled"]
    completed = count_status(absences, "completed")

    attended = count_status(bookings, "attended")
    no_show = count_status(bookings, "no_show")

    rows = [
        ["學生人數", len(data["students"])],
        ["開課中課程", sum(1 for c in data["courses"] if c.get("status", "active") == "active")],
        ["請假筆數（不含已取消）", len(valid)],
        ["　已完成補課", completed],
        ["　已預約補課", count_status(absences, "booked")],
        ["　待預約補課", count_status(absences, "pending")],
        ["已取消請假", count_status(absences, "cancelled")],
        ["補課完成率", percent(completed, len(valid))],
        ["補課到場次數", attended],
        ["補課未到次數", no_show],
        ["補課到場率", percent(attended, attended + no_show)]
    ]

    return ["項目", "數值"], rows


# ==========================================
# 三、各課程統計
# 請假率 = 請假筆數 ÷（選課人數 × 已登記且已上過的堂數）
# ==========================================

def build_course_stats(data):

    today = date.today().isoformat()

    headers = [
        "課程編號", "班級", "科目", "教師", "狀態",
        "選課人數", "已上堂數", "請假筆數", "請假率",
        "已完成", "已預約", "待預約", "已取消", "補課完成率"
    ]

    rows = []

    for course in data["courses"]:

        course_id = course.get("course_id")

        absences = [a for a in data["absences"] if a.get("course_id") == course_id]
        valid = [a for a in absences if a.get("status") != "cancelled"]

        enrolled = sum(1 for e in data["enrollments"] if e.get("course_id") == course_id)

        held = sum(
            1 for lesson in data["lessons"]
            if lesson.get("course_id") == course_id
            and lesson.get("lesson_date", "") <= today
        )

        past_absences = sum(1 for a in valid if a.get("lesson_date", "") <= today)

        completed = count_status(absences, "completed")

        rows.append([
            course_id,
            course.get("class_name", ""),
            course.get("subject", ""),
            course.get("teacher_id", ""),
            "開課中" if course.get("status", "active") == "active" else "已停課",
            enrolled,
            held,
            len(valid),
            percent(past_absences, enrolled * held),
            completed,
            count_status(absences, "booked"),
            count_status(absences, "pending"),
            count_status(absences, "cancelled"),
            percent(completed, len(valid))
        ])

    return headers, rows


# ==========================================
# 四、每月統計
# 請假依「請假日期」的月份，補課依「補課日期」的月份
# ==========================================

def build_monthly_stats(data):

    months = {}

    def month_row(month):
        return months.setdefault(month, {
            "absence": 0, "booked": 0, "attended": 0, "no_show": 0
        })

    for item in data["absences"]:

        if item.get("status") != "cancelled" and item.get("lesson_date"):
            month_row(item["lesson_date"][:7])["absence"] += 1

    for item in data["bookings"]:

        status = item.get("status")

        if status in ["booked", "attended", "no_show"] and item.get("makeup_date"):
            month_row(item["makeup_date"][:7])[status] += 1

    headers = ["月份", "請假筆數", "補課預約中", "補課到場人數", "補課未到人數", "到場率"]

    rows = []

    for month in sorted(months):

        item = months[month]

        rows.append([
            month,
            item["absence"],
            item["booked"],
            item["attended"],
            item["no_show"],
            percent(item["attended"], item["attended"] + item["no_show"])
        ])

    return headers, rows


# ==========================================
# 五、學生統計
# ==========================================

def build_student_stats(data):

    headers = ["學生編號", "姓名", "主要班級", "請假筆數", "已完成補課", "未完成", "補課未到次數"]

    rows = []

    for student in data["students"]:

        student_id = student.get("student_id")

        absences = [
            a for a in data["absences"]
            if a.get("student_id") == student_id and a.get("status") != "cancelled"
        ]

        no_show = sum(
            1 for b in data["bookings"]
            if b.get("student_id") == student_id and b.get("status") == "no_show"
        )

        rows.append([
            student_id,
            student.get("name", ""),
            student.get("class_name", ""),
            len(absences),
            count_status(absences, "completed"),
            sum(1 for a in absences if a.get("status") in ["pending", "booked"]),
            no_show
        ])

    rows.sort(key=lambda row: row[3], reverse=True)

    return headers, rows


# ==========================================
# 六、明細（匯出用）
# ==========================================

def build_absence_detail(data):

    students = {s.get("student_id"): s for s in data["students"]}
    courses = {c.get("course_id"): c for c in data["courses"]}

    headers = ["請假編號", "學生編號", "姓名", "班級", "科目", "請假日期", "原因", "狀態"]

    rows = []

    for item in sorted(data["absences"], key=lambda a: a.get("lesson_date", "")):

        course = courses.get(item.get("course_id"), {})

        rows.append([
            item.get("absence_id"),
            item.get("student_id"),
            students.get(item.get("student_id"), {}).get("name", ""),
            course.get("class_name", ""),
            course.get("subject", ""),
            item.get("lesson_date"),
            item.get("reason"),
            ABSENCE_STATUS.get(item.get("status"), item.get("status"))
        ])

    return headers, rows


def build_booking_detail(data):

    students = {s.get("student_id"): s for s in data["students"]}

    headers = ["預約編號", "學生編號", "姓名", "請假編號", "補課日期", "補課時間", "狀態"]

    rows = []

    for item in sorted(
        data["bookings"],
        key=lambda b: (b.get("makeup_date", ""), b.get("makeup_time", ""))
    ):

        rows.append([
            item.get("booking_id"),
            item.get("student_id"),
            students.get(item.get("student_id"), {}).get("name", ""),
            item.get("absence_id"),
            item.get("makeup_date"),
            item.get("makeup_time"),
            BOOKING_STATUS.get(item.get("status"), item.get("status"))
        ])

    return headers, rows


# ==========================================
# 七、在畫面上顯示表格
# ==========================================

def display_width(text):

    # 中文字佔兩格寬度
    return sum(2 if ord(ch) > 127 else 1 for ch in str(text))


def print_table(title, headers, rows):

    print(f"\n========== {title} ==========")

    if not rows:
        print("目前沒有資料。")
        return

    widths = [
        max(display_width(value) for value in [header] + [row[i] for row in rows])
        for i, header in enumerate(headers)
    ]

    def line(values):
        return " | ".join(
            str(value) + " " * (widths[i] - display_width(value))
            for i, value in enumerate(values)
        )

    print(line(headers))
    print("-+-".join("-" * width for width in widths))

    for row in rows:
        print(line(row))


# ==========================================
# 八、匯出 Excel（沒有安裝 openpyxl 時改匯出 CSV）
# ==========================================

def collect_sheets():

    data = load_all()

    return [
        ("總覽", *build_summary(data)),
        ("課程統計", *build_course_stats(data)),
        ("每月統計", *build_monthly_stats(data)),
        ("學生統計", *build_student_stats(data)),
        ("請假明細", *build_absence_detail(data)),
        ("補課明細", *build_booking_detail(data))
    ]


def export_report():

    os.makedirs(REPORT_DIR, exist_ok=True)

    stamp = datetime.now().strftime("%Y%m%d_%H%M")
    sheets = collect_sheets()

    try:
        from openpyxl import Workbook
        from openpyxl.styles import Alignment, Font, PatternFill

    except ImportError:

        folder = os.path.join(REPORT_DIR, f"統計報表_{stamp}")
        os.makedirs(folder, exist_ok=True)

        for name, headers, rows in sheets:

            with open(
                os.path.join(folder, f"{name}.csv"),
                "w", encoding="utf-8-sig", newline=""
            ) as file:

                writer = csv.writer(file)
                writer.writerow(headers)
                writer.writerows(rows)

        print("\n尚未安裝 openpyxl，已改為匯出 CSV 檔（可直接用 Excel 開啟）：")
        print(folder)
        print("若要匯出單一 Excel 檔，請在命令提示字元執行：pip install openpyxl")

        return folder

    workbook = Workbook()
    workbook.remove(workbook.active)

    header_font = Font(bold=True, color="FFFFFF")
    header_fill = PatternFill("solid", fgColor="2E5395")

    for name, headers, rows in sheets:

        sheet = workbook.create_sheet(name)
        sheet.append(headers)

        for row in rows:
            sheet.append(row)

        for cell in sheet[1]:
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = Alignment(horizontal="center")

        for index, header in enumerate(headers, start=1):

            values = [header] + [row[index - 1] for row in rows]
            width = max(display_width(value) for value in values) + 2

            sheet.column_dimensions[sheet.cell(1, index).column_letter].width = min(width, 40)

        sheet.freeze_panes = "A2"

    path = os.path.join(REPORT_DIR, f"統計報表_{stamp}.xlsx")
    workbook.save(path)

    print("\n統計報表已匯出：")
    print(path)

    return path


# ==========================================
# 九、統計報表選單
# ==========================================

def report_menu():

    while True:

        print("\n========== 統計報表 ==========")
        print("1. 總覽")
        print("2. 各課程請假與補課統計")
        print("3. 每月統計")
        print("4. 學生請假統計")
        print("5. 匯出 Excel 報表")
        print("0. 返回")

        choice = input("請選擇功能：").strip()

        data = load_all()

        if choice == "1":
            print_table("總覽", *build_summary(data))

        elif choice == "2":
            print_table("各課程請假與補課統計", *build_course_stats(data))
            print("※ 請假率 = 請假筆數 ÷（選課人數 × 已登記且已上過的堂數）")

        elif choice == "3":
            print_table("每月統計", *build_monthly_stats(data))

        elif choice == "4":
            print_table("學生請假統計", *build_student_stats(data))

        elif choice == "5":
            export_report()

        elif choice == "0":
            break

        else:
            print("選項錯誤！")
