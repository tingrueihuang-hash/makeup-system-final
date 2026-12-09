
import data_manager

from datetime import date, timedelta


# ==========================================
# 一、補課時段設定
# 時段、人數上限、可預約範圍改由「系統設定」管理（data/settings.json）
# ==========================================

import settings

# 星期中文名稱（修正：原本使用 %A 會顯示英文星期）
WEEKDAY_NAMES = {
    0: "星期一",
    1: "星期二",
    2: "星期三",
    3: "星期四",
    4: "星期五",
    5: "星期六",
    6: "星期日"
}


def get_weekday_name(date_text):

    return WEEKDAY_NAMES[date.fromisoformat(date_text).weekday()]


# ==========================================
# 二、日期處理
# ==========================================

def add_months(original_date, months):

    month = original_date.month - 1 + months

    year = original_date.year + month // 12
    month = month % 12 + 1

    # 計算目標月份最後一天
    if month == 12:
        next_month = date(year + 1, 1, 1)
    else:
        next_month = date(year, month + 1, 1)

    last_day = (next_month - timedelta(days=1)).day

    day = min(original_date.day, last_day)

    return date(year, month, day)


def get_available_dates():

    today = date.today()
    end_date = add_months(today, settings.get_booking_months())

    dates = []

    current_date = today

    while current_date <= end_date:

        dates.append(
            current_date.strftime("%Y-%m-%d")
        )

        current_date += timedelta(days=1)

    return dates


# ==========================================
# 三、取得指定日期的補課時段
# ==========================================

def get_available_slots(makeup_date):

    return settings.get_slots(makeup_date)


# ==========================================
# 四、計算指定時段已預約人數
# ==========================================

def count_bookings():

    # 一次算出所有（日期, 時段）的已預約人數，避免重複計算
    counts = {}

    for booking in data_manager.read_data("bookings.csv"):

        if booking.get("status") in ["booked", "attended"]:

            key = (booking.get("makeup_date"), booking.get("makeup_time"))
            counts[key] = counts.get(key, 0) + 1

    return counts


def get_booked_count(makeup_date, makeup_time):

    return count_bookings().get((makeup_date, makeup_time), 0)


# ==========================================
# 五、計算指定時段剩餘名額
# ==========================================

def get_remaining_capacity(makeup_date, makeup_time):

    booked_count = get_booked_count(
        makeup_date,
        makeup_time
    )

    return max(0, settings.get_capacity(makeup_date) - booked_count)


# ==========================================
# 六、取得某一天所有時段的名額
# ==========================================

def get_daily_capacity(makeup_date, counts=None):

    if counts is None:
        counts = count_bookings()

    capacity = settings.get_capacity(makeup_date)

    results = []

    for slot in get_available_slots(makeup_date):

        booked = counts.get((makeup_date, slot), 0)

        results.append({
            "date": makeup_date,
            "time": slot,
            "booked": booked,
            "capacity": capacity,
            "remaining": max(0, capacity - booked)
        })

    return results


# ==========================================
# 七、顯示每日補課名額
# ==========================================

def show_daily_capacity(makeup_date):

    print(f"\n========== {makeup_date} 補課名額 ==========")

    capacity_list = get_daily_capacity(makeup_date)

    for item in capacity_list:

        print(
            f"{item['time']} "
            f"| 已預約：{item['booked']} 人 "
            f"| 剩餘：{item['remaining']} 人"
        )


# ==========================================
# 八、顯示名額總表（每頁兩週，一天一行）
# ==========================================

PAGE_DAYS = 14


def show_all_capacity():

    dates = get_available_dates()
    counts = count_bookings()

    special_dates = settings.load_settings().get("special_dates", {})

    page = 0
    total_pages = (len(dates) + PAGE_DAYS - 1) // PAGE_DAYS

    while True:

        page_dates = dates[page * PAGE_DAYS:(page + 1) * PAGE_DAYS]

        print(
            f"\n========== 補課名額總表"
            f"（第 {page + 1}／{total_pages} 頁）=========="
        )
        print("格式：時段 剩餘／上限")

        for makeup_date in page_dates:

            daily = get_daily_capacity(makeup_date, counts)

            if daily:
                text = "　".join(
                    f"{item['time']} {item['remaining']}／{item['capacity']}"
                    for item in daily
                )
            else:
                text = "不開放補課"

            note = special_dates.get(makeup_date, {}).get("note", "")

            print(
                f"{makeup_date[5:]}（{get_weekday_name(makeup_date)[-1]}）"
                f"　{text}"
                f"{'　※' + note if note else ''}"
            )

        print("\nEnter：下一頁　P：上一頁　0：返回")

        action = input("請選擇：").strip().upper()

        if action == "0":
            break

        if action == "P":
            page = max(0, page - 1)

        elif page + 1 < total_pages:
            page += 1

        else:
            print("已經是最後一頁。")
            break


# ==========================================
# 九、取得尚未預約的請假紀錄
# ==========================================

def get_pending_absences():

    absences = data_manager.read_data("absences.csv")

    pending = []

    for absence in absences:

        if absence.get("status") == "pending":

            pending.append(absence)

    return pending


# ==========================================
# 十、取得學生姓名
# ==========================================

def get_student_name(student_id):

    students = data_manager.read_data("students.csv")

    for student in students:

        if str(student.get("student_id", "")) == str(student_id):

            return student.get("name", "未知學生")

    return "未知學生"


# ==========================================
# 十一、取得課程名稱
# ==========================================

def get_course_name(course_id):

    courses = data_manager.read_data("courses.csv")

    for course in courses:

        if str(course.get("course_id", "")) == str(course_id):

            return (
                f"{course.get('class_name', '')} "
                f"{course.get('subject', '')}"
            ).strip()

    return "未知課程"


# ==========================================
# 新增、取得請假對應的授課紀錄
# ==========================================

def get_lesson_for_absence(absence):

    lessons = data_manager.read_data("lessons.csv")

    lesson_id = str(absence.get("lesson_id", "")).strip()

    # 先用已連結的課堂編號尋找
    if lesson_id:

        for lesson in lessons:

            if str(lesson.get("lesson_id", "")).strip() == lesson_id:
                return lesson

    # 尚未連結時，用課程及日期尋找
    for lesson in lessons:

        if (
            str(lesson.get("course_id", "")) == str(absence.get("course_id", ""))
            and lesson.get("lesson_date") == absence.get("lesson_date")
        ):
            return lesson

    return None


# ==========================================
# 新增、顯示授課內容（補課時要補的內容）
# ==========================================

LESSON_LABELS = [
    ("content", "授課內容"),
    ("video_name", "教學影片"),
    ("worksheet", "講義內容"),
    ("homework", "今日作業"),
    ("exam", "考試內容"),
    ("next_exam", "下次考試範圍")
]


def show_lesson_info(lesson):

    print("\n---------- 補課內容 ----------")

    if lesson is None:
        print("教師尚未登記這堂課的授課內容。")
        print("------------------------------")
        return

    for field, label in LESSON_LABELS:

        value = str(lesson.get(field, "")).strip()

        print(f"{label}：{value if value else '（未填寫）'}")

    print("------------------------------")


# ==========================================
# 十二、顯示待預約請假清單
# ==========================================

def show_pending_absences():

    absences = get_pending_absences()

    print("\n========== 待預約補課清單 ==========")

    if not absences:

        print("目前沒有待預約的請假紀錄。")
        return []

    for index, absence in enumerate(absences, start=1):

        student_name = get_student_name(
            absence.get("student_id", "")
        )

        course_name = get_course_name(
            absence.get("course_id", "")
        )

        lesson_note = (
            ""
            if get_lesson_for_absence(absence)
            else " | ※教師尚未登記授課內容"
        )

        print(
            f"{index}. "
            f"{student_name} | "
            f"{course_name} | "
            f"請假日期：{absence.get('lesson_date', '')} | "
            f"原因：{absence.get('reason', '')}"
            f"{lesson_note}"
        )

    return absences


# ==========================================
# 十三、選擇請假紀錄
# ==========================================

def choose_pending_absence():

    absences = show_pending_absences()

    if not absences:
        return None

    print("0. 返回")

    choice = input("請選擇要預約的學生：").strip()

    if choice == "0":
        return None

    if not choice.isdigit():
        print("請輸入正確的數字！")
        return None

    index = int(choice) - 1

    if index < 0 or index >= len(absences):

        print("選擇錯誤！")
        return None

    return absences[index]


# ==========================================
# 十四、選擇補課日期
# ==========================================

def choose_makeup_date(after_date=None):

    dates = get_available_dates()

    print("\n========== 選擇補課日期 ==========")

    print(f"可選擇今天起未來 {settings.get_booking_months()} 個月內的日期。")

    # 新功能：補課日期必須晚於請假日期
    if after_date:

        dates = [
            item for item in dates
            if item > after_date
        ]

        print(f"補課日期必須晚於請假日期（{after_date}）。")

    # 只顯示至少有一個剩餘名額的日期
    available_dates = []

    counts = count_bookings()

    for makeup_date in dates:

        daily_capacity = get_daily_capacity(makeup_date, counts)

        if any(
            item["remaining"] > 0
            for item in daily_capacity
        ):

            available_dates.append(makeup_date)

    if not available_dates:

        print("目前沒有可預約的日期。")
        return None

    for index, makeup_date in enumerate(
        available_dates,
        start=1
    ):

        weekday = get_weekday_name(makeup_date)

        print(
            f"{index}. {makeup_date} ({weekday})"
        )

    print("0. 返回")

    choice = input("請選擇日期：").strip()

    if choice == "0":
        return None

    if not choice.isdigit():
        print("請輸入正確的數字！")
        return None

    index = int(choice) - 1

    if index < 0 or index >= len(available_dates):

        print("日期選擇錯誤！")
        return None

    return available_dates[index]


# ==========================================
# 十五、選擇補課時段
# ==========================================

def choose_makeup_time(makeup_date):

    capacity_list = get_daily_capacity(makeup_date)

    print(f"\n========== {makeup_date} 時段選擇 ==========")

    available_slots = []

    for item in capacity_list:

        print(
            f"{item['time']} "
            f"| 已預約 {item['booked']} 人 "
            f"| 剩餘 {item['remaining']} 人"
        )

        if item["remaining"] > 0:
            available_slots.append(item["time"])

    if not available_slots:

        print("這一天的所有時段都已額滿。")
        return None

    choice = input("請輸入補課時間（例如 18:00）：").strip()

    if choice not in available_slots:

        print("時段錯誤或名額已滿！")
        return None

    return choice


# ==========================================
# 十六、建立補課預約
# ==========================================

def create_booking(absence, makeup_date, makeup_time):

    # 再次檢查請假紀錄狀態
    absences = data_manager.read_data("absences.csv")

    target_absence = None

    for item in absences:

        if item.get("absence_id") == absence.get("absence_id"):

            target_absence = item
            break

    if target_absence is None:

        print("找不到這筆請假紀錄！")
        return False

    if target_absence.get("status") != "pending":

        print("這筆請假紀錄已經預約或處理，不能重複預約！")
        return False

    # 檢查日期格式及是否在允許範圍
    try:
        selected_date = date.fromisoformat(makeup_date)
    except ValueError:
        print("日期格式錯誤！")
        return False

    today = date.today()
    months = settings.get_booking_months()
    end_date = add_months(today, months)

    if selected_date < today or selected_date > end_date:

        print(f"只能預約今天起未來 {months} 個月內的日期！")
        return False

    # 新功能：補課日期必須晚於請假日期
    lesson_date = str(target_absence.get("lesson_date", "")).strip()

    if lesson_date and makeup_date <= lesson_date:

        print("補課日期必須晚於請假日期！")
        print("請假日期：", lesson_date)
        return False

    # 新功能：教師須先登記授課內容
    lesson = get_lesson_for_absence(target_absence)

    if settings.require_lesson_record() and lesson is None:

        print("教師尚未登記這堂課的授課內容，暫時不能預約補課！")
        return False

    # 檢查時段是否符合星期規則
    allowed_slots = get_available_slots(makeup_date)

    if makeup_time not in allowed_slots:

        print("該日期沒有這個補課時段！")
        return False

    # 檢查是否已有有效預約
    bookings = data_manager.read_data("bookings.csv")

    for booking in bookings:

        if (
            booking.get("absence_id") == absence.get("absence_id")
            and booking.get("status") in ["booked", "attended"]
        ):

            print("這筆請假紀錄已經有補課預約！")
            return False

    # 檢查剩餘名額
    remaining = get_remaining_capacity(
        makeup_date,
        makeup_time
    )

    if remaining <= 0:

        print("這個時段已經額滿！")
        return False

    # 建立預約資料
    booking_id = data_manager.next_id(
        "bookings.csv",
        "booking_id",
        "B"
    )

    new_booking = {
        "booking_id": booking_id,
        "student_id": absence.get("student_id", ""),
        "absence_id": absence.get("absence_id", ""),
        "makeup_date": makeup_date,
        "makeup_time": makeup_time,
        "status": "booked"
    }

    data_manager.add_record(
        "bookings.csv",
        new_booking
    )

    # 更新請假狀態
    success = data_manager.update_record(
        "absences.csv",
        "absence_id",
        absence.get("absence_id"),
        {
            "status": "booked",
            "lesson_id": (
                lesson.get("lesson_id", "")
                if lesson
                else target_absence.get("lesson_id", "")
            )
        }
    )

    if not success:

        # 如果請假紀錄更新失敗，撤銷剛建立的預約
        data_manager.update_record(
            "bookings.csv",
            "booking_id",
            booking_id,
            {"status": "cancelled"}
        )

        print("請假紀錄更新失敗，預約已取消。")
        return False

    print("\n補課預約成功！")
    print("預約編號：", booking_id)
    print("學生姓名：", get_student_name(absence.get("student_id")))
    print("補課日期：", makeup_date)
    print("補課時間：", makeup_time)

    return True


# ==========================================
# 十七、完整預約流程
# ==========================================

def book_makeup():

    absence = choose_pending_absence()

    if absence is None:
        return

    print("\n========== 預約學生資料 ==========")

    print(
        "學生：",
        get_student_name(absence.get("student_id"))
    )

    print(
        "課程：",
        get_course_name(absence.get("course_id"))
    )

    print(
        "原請假日期：",
        absence.get("lesson_date")
    )

    # 新功能：顯示要補的授課內容
    lesson = get_lesson_for_absence(absence)

    show_lesson_info(lesson)

    if settings.require_lesson_record() and lesson is None:

        print("請先請教師登記這堂課的授課內容，再預約補課。")
        return

    makeup_date = choose_makeup_date(
        absence.get("lesson_date", "")
    )

    if makeup_date is None:
        return

    makeup_time = choose_makeup_time(makeup_date)

    if makeup_time is None:
        return

    print("\n========== 預約確認 ==========")

    print("學生：", get_student_name(absence.get("student_id")))
    print("課程：", get_course_name(absence.get("course_id")))
    print("補課日期：", makeup_date)
    print("補課時間：", makeup_time)

    if lesson:
        print("教學影片：", lesson.get("video_name", "") or "（未填寫）")

    confirm = input("確定要預約嗎？（Y/N）：").strip().upper()

    if confirm != "Y":

        print("已取消操作。")
        return

    create_booking(
        absence,
        makeup_date,
        makeup_time
    )


# ==========================================
# 十八、查詢所有補課預約
# ==========================================

def show_all_bookings():

    bookings = data_manager.read_data("bookings.csv")

    print("\n========== 補課預約紀錄 ==========")

    if not bookings:

        print("目前沒有補課預約紀錄。")
        return

    bookings.sort(
        key=lambda item: (
            item.get("makeup_date", ""),
            item.get("makeup_time", "")
        )
    )

    for booking in bookings:

        status_mapping = {
            "booked": "已預約",
            "attended": "已到場",
            "no_show": "未到",
            "cancelled": "已取消"
        }

        status_name = status_mapping.get(
            booking.get("status", ""),
            booking.get("status", "")
        )

        print(
            f"預約編號：{booking.get('booking_id')} | "
            f"學生：{get_student_name(booking.get('student_id'))} | "
            f"日期：{booking.get('makeup_date')} | "
            f"時間：{booking.get('makeup_time')} | "
            f"狀態：{status_name}"
        )


# ==========================================
# 十九、取消補課預約
# ==========================================

def cancel_booking():

    bookings = data_manager.read_data("bookings.csv")

    active_bookings = [
        item for item in bookings
        if item.get("status") == "booked"
    ]

    print("\n========== 取消補課預約 ==========")

    if not active_bookings:

        print("目前沒有可以取消的預約。")
        return

    for index, booking in enumerate(
        active_bookings,
        start=1
    ):

        print(
            f"{index}. "
            f"{get_student_name(booking.get('student_id'))} | "
            f"{booking.get('makeup_date')} | "
            f"{booking.get('makeup_time')} | "
            f"預約編號：{booking.get('booking_id')}"
        )

    print("0. 返回")

    choice = input("請選擇要取消的預約：").strip()

    if choice == "0":
        return

    if not choice.isdigit():
        print("輸入錯誤！")
        return

    index = int(choice) - 1

    if index < 0 or index >= len(active_bookings):
        print("選擇錯誤！")
        return

    booking = active_bookings[index]

    confirm = input("確定取消這筆預約嗎？（Y/N）：").strip().upper()

    if confirm != "Y":
        print("已取消操作。")
        return

    success = data_manager.update_record(
        "bookings.csv",
        "booking_id",
        booking.get("booking_id"),
        {"status": "cancelled"}
    )

    if not success:

        print("取消預約失敗！")
        return

    # 將原請假紀錄恢復為待預約
    absence_success = data_manager.update_record(
        "absences.csv",
        "absence_id",
        booking.get("absence_id"),
        {"status": "pending"}
    )

    if absence_success:

        print("預約已取消，名額已釋出。")

    else:

        print("預約已取消，但找不到原請假紀錄，請檢查資料。")


# ==========================================
# 二十、行政端補課預約選單
# ==========================================

def booking_menu(current_user=None):

    if current_user is not None:

        if current_user.get("role") != "admin":

            print("只有行政端可以管理補課預約！")
            return

    while True:

        print("\n========== 補課預約管理 ==========")

        print("1. 替學生預約補課")
        print("2. 查詢名額總表")
        print("3. 查詢指定日期名額")
        print("4. 查詢所有預約紀錄")
        print("5. 取消補課預約")
        print("0. 返回")

        choice = input("請選擇功能：").strip()

        if choice == "1":

            book_makeup()

        elif choice == "2":

            show_all_capacity()

        elif choice == "3":

            makeup_date = choose_makeup_date()

            if makeup_date:
                show_daily_capacity(makeup_date)

        elif choice == "4":

            show_all_bookings()

        elif choice == "5":

            cancel_booking()

        elif choice == "0":

            break

        else:

            print("選項錯誤，請重新輸入。")


# ==========================================
# 二十一、單獨測試
# ==========================================

if __name__ == "__main__":

    data_manager.ensure_data_files()

    booking_menu({
        "user_id": "ADMIN",
        "role": "admin"
    })

