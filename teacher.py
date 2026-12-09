
import data_manager

from datetime import date, timedelta


# ==========================================
# 一、星期轉換
# ==========================================

WEEKDAY_NAMES = {
    0: "星期一",
    1: "星期二",
    2: "星期三",
    3: "星期四",
    4: "星期五",
    5: "星期六",
    6: "星期日"
}


def get_weekday_name(target_date):

    return WEEKDAY_NAMES[target_date.weekday()]


# ==========================================
# 二、取得教師課程
# ==========================================

def get_teacher_courses(teacher_id):

    courses = data_manager.read_data("courses.csv")

    teacher_courses = []

    for course in courses:

        if str(course.get("teacher_id", "")).strip() == str(teacher_id):

            teacher_courses.append(course)

    return teacher_courses


# ==========================================
# 三、產生課程顯示名稱
# ==========================================

def get_course_label(course):

    return (
        f"{course.get('subject', '')} "
        f"{course.get('class_name', '')}"
    ).strip()


def get_lesson_label(course, lesson_date):

    return (
        f"{lesson_date} "
        f"{get_course_label(course)}"
    )


# ==========================================
# 四、取得課程可登記日期
# ==========================================

def get_course_dates(course, days_back=56, days_ahead=90):

    # 修正：原本只列出今天以後的日期，老師無法補登已上過的課。
    # 現在同時列出過去 days_back 天（預設 8 週）及未來 days_ahead 天。

    dates = []

    today = date.today()

    weekday_text = str(
        course.get("weekday", "")
    ).strip()

    # 同時容許星期一及週一格式
    weekday_mapping = {
        "星期一": 0,
        "星期二": 1,
        "星期三": 2,
        "星期四": 3,
        "星期五": 4,
        "星期六": 5,
        "星期日": 6,
        "週一": 0,
        "週二": 1,
        "週三": 2,
        "週四": 3,
        "週五": 4,
        "週六": 5,
        "週日": 6
    }

    target_weekday = weekday_mapping.get(weekday_text)

    if target_weekday is None:
        return dates

    for offset in range(-days_back, days_ahead + 1):

        target_date = today + timedelta(days=offset)

        if target_date.weekday() == target_weekday:

            dates.append(
                target_date.strftime("%Y-%m-%d")
            )

    return dates


# ==========================================
# 五、選擇教師課程
# ==========================================

def choose_course(teacher_id, active_only=False):

    courses = [
        course for course in get_teacher_courses(teacher_id)
        if str(course.get("course_id", "")).strip()
    ]

    # 登記新授課內容時，只列出開課中的課程
    if active_only:
        courses = [
            course for course in courses
            if course.get("status", "active") == "active"
        ]

    if not courses:

        print("目前沒有分配給你的課程。" if not active_only else "目前沒有開課中的課程。")
        return None

    print("\n========== 我的課程 ==========")

    for index, course in enumerate(courses, start=1):

        print(
            f"{index}. "
            f"{get_course_label(course)} "
            f"| {course.get('weekday', '')} "
            f"| {course.get('start_time', '')}"
            f"{'' if course.get('status', 'active') == 'active' else ' | 已停課'}"
        )

    print("0. 返回")

    choice = input("請選擇課程：").strip()

    if choice == "0":
        return None

    if not choice.isdigit():
        print("請輸入正確的數字！")
        return None

    index = int(choice) - 1

    if index < 0 or index >= len(courses):
        print("課程選擇錯誤！")
        return None

    return courses[index]


# ==========================================
# 六、選擇課程日期
# ==========================================

def choose_lesson_date(course):

    dates = get_course_dates(course)

    if not dates:

        print("無法取得課程日期。")
        print("請檢查 courses.csv 的 weekday 欄位。")
        return None

    print("\n========== 選擇授課日期 ==========")
    print("可選擇過去 8 週至未來 90 天內的上課日期。")

    today_text = date.today().strftime("%Y-%m-%d")

    registered_dates = {
        lesson.get("lesson_date", "")
        for lesson in data_manager.read_data("lessons.csv")
        if str(lesson.get("course_id", "")) == str(course.get("course_id", ""))
    }

    for index, lesson_date in enumerate(dates, start=1):

        weekday = get_weekday_name(
            date.fromisoformat(lesson_date)
        )

        # 標示日期狀態，方便老師辨認
        notes = []

        if lesson_date == today_text:
            notes.append("今天")
        elif lesson_date < today_text:
            notes.append("已過")

        if lesson_date in registered_dates:
            notes.append("已登記")

        note_text = f" 【{'、'.join(notes)}】" if notes else ""

        print(
            f"{index}. {lesson_date} "
            f"{get_course_label(course)} "
            f"({weekday}){note_text}"
        )

    print("0. 返回")

    choice = input("請選擇日期：").strip()

    if choice == "0":
        return None

    if not choice.isdigit():
        print("請輸入正確的數字！")
        return None

    index = int(choice) - 1

    if index < 0 or index >= len(dates):
        print("日期選擇錯誤！")
        return None

    return dates[index]


# ==========================================
# 七、取得授課紀錄
# ==========================================

def get_course_lesson(course_id, lesson_date):

    lessons = data_manager.read_data("lessons.csv")

    for lesson in lessons:

        if (
            str(lesson.get("course_id", "")) == str(course_id)
            and lesson.get("lesson_date") == lesson_date
        ):

            return lesson

    return None


# ==========================================
# 八、輸入授課內容
# ==========================================

def input_lesson_content(existing=None):

    if existing is None:
        existing = {}

    print("\n========== 授課內容登記 ==========")
    print("直接按 Enter 可保留原本內容。")

    fields = [
        ("content", "今日授課內容"),
        ("video_name", "教學影片"),
        ("worksheet", "講義內容"),
        ("exam", "考試內容"),
        ("homework", "今日作業"),
        ("next_exam", "下次考試範圍")
    ]

    record = {}

    for field, label in fields:

        old_value = existing.get(field, "")

        print(f"\n{label}")

        if old_value:
            print(f"原內容：{old_value}")

        value = input("請輸入：").strip()

        if value == "":
            value = old_value

        record[field] = value

    return record


# ==========================================
# 九、自動連結先前登記的請假紀錄
# ==========================================

def link_absences(lesson):

    absences = data_manager.read_data("absences.csv")

    updated = 0

    for absence in absences:

        same_course = (
            str(absence.get("course_id", ""))
            == str(lesson.get("course_id", ""))
        )

        same_date = (
            absence.get("lesson_date")
            == lesson.get("lesson_date")
        )

        no_lesson_id = (
            not str(absence.get("lesson_id", "")).strip()
        )

        if same_course and same_date and no_lesson_id:

            absence["lesson_id"] = lesson["lesson_id"]
            updated += 1

    if updated:
        data_manager.write_data("absences.csv", absences)

    return updated


# ==========================================
# 十、登記或修改授課內容
# ==========================================

def register_lesson(teacher_id):

    course = choose_course(teacher_id, active_only=True)

    if course is None:
        return

    lesson_date = choose_lesson_date(course)

    if lesson_date is None:
        return

    course_id = course["course_id"]

    existing = get_course_lesson(
        course_id,
        lesson_date
    )

    if existing:

        print("\n這堂課已經登記過了！")
        print("課程：", get_course_label(course))
        print("日期：", lesson_date)

        print("\n1. 修改原本紀錄")
        print("0. 返回")

        choice = input("請選擇：").strip()

        if choice != "1":
            return

        new_content = input_lesson_content(existing)

        data_manager.update_record(
            "lessons.csv",
            "lesson_id",
            existing["lesson_id"],
            new_content
        )

        print("\n授課紀錄修改成功！")

    else:

        print("\n準備登記新授課紀錄。")

        new_content = input_lesson_content()

        lesson_id = data_manager.next_id(
            "lessons.csv",
            "lesson_id",
            "L"
        )

        lesson = {
            "lesson_id": lesson_id,
            "course_id": course_id,
            "lesson_date": lesson_date,
            **new_content
        }

        data_manager.add_record(
            "lessons.csv",
            lesson
        )

        print("\n授課紀錄新增成功！")
        print("課堂編號：", lesson_id)

    # 無論新增或修改，都檢查是否有尚未連結的請假紀錄
    saved_lesson = get_course_lesson(
        course_id,
        lesson_date
    )

    linked_count = link_absences(saved_lesson)

    if linked_count:

        print(
            f"已自動連結 {linked_count} 筆先前的請假紀錄。"
        )


# ==========================================
# 十一、查詢授課紀錄
# ==========================================

def query_lesson(teacher_id):

    course = choose_course(teacher_id)

    if course is None:
        return

    lessons = data_manager.read_data("lessons.csv")

    course_lessons = [
        lesson for lesson in lessons
        if str(lesson.get("course_id", ""))
        == str(course["course_id"])
    ]

    if not course_lessons:

        print("目前沒有這門課的授課紀錄。")
        return

    course_lessons.sort(
        key=lambda item: item.get("lesson_date", ""),
        reverse=True
    )

    print("\n========== 授課紀錄 ==========")

    for index, lesson in enumerate(course_lessons, start=1):

        print(
            f"{index}. "
            f"{lesson.get('lesson_date', '')} "
            f"{get_course_label(course)}"
        )

    print("0. 返回")

    choice = input("請選擇要查看的紀錄：").strip()

    if choice == "0":
        return

    if not choice.isdigit():
        print("輸入錯誤！")
        return

    index = int(choice) - 1

    if index < 0 or index >= len(course_lessons):
        print("選擇錯誤！")
        return

    lesson = course_lessons[index]

    print("\n========== 授課詳細資料 ==========")

    labels = {
        "lesson_date": "授課日期",
        "content": "授課內容",
        "video_name": "教學影片",
        "worksheet": "講義內容",
        "exam": "考試內容",
        "homework": "今日作業",
        "next_exam": "下次考試範圍"
    }

    for field, label in labels.items():

        print(
            f"{label}：{lesson.get(field, '')}"
        )


# ==========================================
# 十二、修改既有授課紀錄
# ==========================================

def edit_lesson(teacher_id):

    course = choose_course(teacher_id)

    if course is None:
        return

    lessons = data_manager.read_data("lessons.csv")

    course_lessons = [
        lesson for lesson in lessons
        if str(lesson.get("course_id", ""))
        == str(course["course_id"])
    ]

    if not course_lessons:

        print("目前沒有可以修改的紀錄。")
        return

    course_lessons.sort(
        key=lambda item: item.get("lesson_date", ""),
        reverse=True
    )

    print("\n========== 選擇修改紀錄 ==========")

    for index, lesson in enumerate(course_lessons, start=1):

        print(
            f"{index}. "
            f"{lesson.get('lesson_date', '')} "
            f"{get_course_label(course)}"
        )

    print("0. 返回")

    choice = input("請選擇要修改的紀錄：").strip()

    if choice == "0":
        return

    if not choice.isdigit():
        print("輸入錯誤！")
        return

    index = int(choice) - 1

    if index < 0 or index >= len(course_lessons):
        print("選擇錯誤！")
        return

    lesson = course_lessons[index]

    new_content = input_lesson_content(lesson)

    success = data_manager.update_record(
        "lessons.csv",
        "lesson_id",
        lesson["lesson_id"],
        new_content
    )

    if success:
        print("\n授課紀錄修改成功！")
    else:
        print("\n修改失敗！")


# ==========================================
# 新增、查看學生請假與補課進度
# ==========================================

ABSENCE_STATUS_NAMES = {
    "pending": "待預約補課",
    "booked": "已預約補課",
    "completed": "已完成補課",
    "cancelled": "已取消請假"
}


def view_absence_progress(teacher_id):

    courses = [
        course for course in get_teacher_courses(teacher_id)
        if str(course.get("course_id", "")).strip()
    ]

    if not courses:
        print("目前沒有分配給你的課程。")
        return

    absences = data_manager.read_data("absences.csv")
    bookings = data_manager.read_data("bookings.csv")
    students = data_manager.read_data("students.csv")
    lessons = data_manager.read_data("lessons.csv")

    student_lookup = {
        item.get("student_id"): item.get("name", "未知學生")
        for item in students
    }

    # 已登記授課內容的（課程, 日期）
    registered = {
        (str(item.get("course_id", "")), item.get("lesson_date", ""))
        for item in lessons
    }

    print("\n========== 學生請假與補課進度 ==========")

    total_count = 0

    for course in courses:

        course_id = str(course.get("course_id", ""))

        course_absences = [
            item for item in absences
            if str(item.get("course_id", "")) == course_id
        ]

        course_absences.sort(
            key=lambda item: item.get("lesson_date", ""),
            reverse=True
        )

        print(f"\n【{get_course_label(course)}】{course.get('weekday', '').strip()}")

        if not course_absences:
            print("  目前沒有學生請假。")
            continue

        # 統計各狀態人數
        counts = {}

        for item in course_absences:
            status = item.get("status", "")
            counts[status] = counts.get(status, 0) + 1

        summary = "、".join(
            f"{ABSENCE_STATUS_NAMES.get(key, key)} {value} 筆"
            for key, value in counts.items()
        )

        print(f"  共 {len(course_absences)} 筆請假：{summary}")

        for item in course_absences:

            total_count += 1

            status = item.get("status", "")

            # 找出最近一筆補課預約
            related = [
                b for b in bookings
                if b.get("absence_id") == item.get("absence_id")
            ]

            related.sort(
                key=lambda b: (
                    b.get("makeup_date", ""),
                    b.get("makeup_time", "")
                )
            )

            detail = ""

            if status == "booked" and related:
                last = related[-1]
                detail = f"（補課：{last.get('makeup_date')} {last.get('makeup_time')}）"

            elif status == "completed" and related:
                last = related[-1]
                detail = f"（已於 {last.get('makeup_date')} 補課）"

            elif status == "pending":
                no_show = [b for b in related if b.get("status") == "no_show"]
                if no_show:
                    detail = f"（曾預約未到 {len(no_show)} 次）"

            print(
                f"  - {item.get('lesson_date', '')} | "
                f"{student_lookup.get(item.get('student_id'), '未知學生')} | "
                f"{ABSENCE_STATUS_NAMES.get(status, status)}{detail}"
            )

            # 提醒老師：未登記授課內容時學生無法預約補課
            if (
                status == "pending"
                and (course_id, item.get("lesson_date", "")) not in registered
            ):
                print("      ※ 這堂課尚未登記授課內容，學生暫時無法預約補課，請盡快登記。")

    if total_count == 0:
        print("\n你的課程目前都沒有學生請假。")


# ==========================================
# 十三、教師主選單
# ==========================================

def teacher_menu(current_user):

    teacher_id = current_user.get("user_id")

    while True:

        print("\n========== 教師管理系統 ==========")
        print("登入教師：", teacher_id)

        print("1. 登記授課內容")
        print("2. 查詢授課紀錄")
        print("3. 修改授課紀錄")
        print("4. 查看學生請假與補課進度")
        print("0. 登出")

        choice = input("請選擇功能：").strip()

        if choice == "1":

            register_lesson(teacher_id)

        elif choice == "2":

            query_lesson(teacher_id)

        elif choice == "3":

            edit_lesson(teacher_id)

        elif choice == "4":

            view_absence_progress(teacher_id)

        elif choice == "0":

            print("教師已登出。")
            break

        else:

            print("選項錯誤，請重新輸入。")


# ==========================================
# 十四、單獨測試教師模組
# ==========================================

if __name__ == "__main__":

    data_manager.ensure_data_files()

    teacher_id = input("請輸入教師帳號：").strip()

    teacher_menu({
        "user_id": teacher_id,
        "role": "teacher"
    })

