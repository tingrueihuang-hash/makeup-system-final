# -*- coding: utf-8 -*-

# ==========================================
# 課程管理模組（行政端）
# 新增、查詢、修改、停課／復課、查看課程學生名單
# ==========================================

import data_manager
import settings


WEEKDAYS = [
    "星期一",
    "星期二",
    "星期三",
    "星期四",
    "星期五",
    "星期六",
    "星期日"
]

STATUS_NAMES = {
    "active": "開課中",
    "stopped": "已停課"
}


# ==========================================
# 一、共用查詢
# ==========================================

def get_courses(active_only=False):

    courses = [
        course for course in data_manager.read_data("courses.csv")
        if str(course.get("course_id", "")).strip()
    ]

    if active_only:
        courses = [
            course for course in courses
            if course.get("status", "active") == "active"
        ]

    return courses


def course_label(course):

    return (
        f"{course.get('class_name', '')} "
        f"{course.get('subject', '')}"
    ).strip()


def course_detail(course, teacher_lookup=None):

    teacher_id = course.get("teacher_id", "")

    return (
        f"{course.get('course_id')} | "
        f"{course_label(course)} | "
        f"{course.get('weekday', '')} {course.get('start_time', '')} | "
        f"教師：{teacher_id} | "
        f"{STATUS_NAMES.get(course.get('status', 'active'), '')}"
    )


def get_teachers():

    return [
        user for user in data_manager.read_data("users.csv")
        if user.get("role") == "teacher"
    ]


def get_enrolled_student_ids(course_id):

    return [
        row.get("student_id")
        for row in data_manager.read_data("enrollments.csv")
        if row.get("course_id") == course_id
    ]


def get_student_courses(student_id, active_only=False):

    course_ids = {
        row.get("course_id")
        for row in data_manager.read_data("enrollments.csv")
        if row.get("student_id") == student_id
    }

    return [
        course for course in get_courses(active_only)
        if course.get("course_id") in course_ids
    ]


def choose_from_list(items, label_function, prompt):

    if not items:
        return None

    for index, item in enumerate(items, start=1):
        print(f"{index}. {label_function(item)}")

    print("0. 返回")

    choice = input(prompt).strip()

    if not choice.isdigit() or not (1 <= int(choice) <= len(items)):

        if choice != "0":
            print("選擇錯誤！")

        return None

    return items[int(choice) - 1]


# ==========================================
# 二、輸入課程欄位
# ==========================================

def input_teacher(current=""):

    teachers = get_teachers()

    if not teachers:
        print("目前沒有教師帳號，請先到「帳號管理」新增教師。")
        return None

    print("\n授課教師：")

    for index, teacher in enumerate(teachers, start=1):
        print(f"{index}. {teacher.get('user_id')}")

    hint = f"（目前 {current}，Enter 保留）" if current else ""

    choice = input(f"請選擇教師{hint}：").strip()

    if choice == "" and current:
        return current

    if not choice.isdigit() or not (1 <= int(choice) <= len(teachers)):
        print("選擇錯誤！")
        return None

    return teachers[int(choice) - 1].get("user_id")


def input_weekday(current=""):

    print("\n上課星期：")

    for index, name in enumerate(WEEKDAYS, start=1):
        print(f"{index}. {name}")

    hint = f"（目前 {current}，Enter 保留）" if current else ""

    choice = input(f"請選擇星期{hint}：").strip()

    if choice == "" and current:
        return current

    if not choice.isdigit() or not (1 <= int(choice) <= 7):
        print("選擇錯誤！")
        return None

    return WEEKDAYS[int(choice) - 1]


def input_start_time(current=""):

    hint = f"（目前 {current}，Enter 保留）" if current else ""

    text = input(f"上課時間 HH:MM{hint}：").strip()

    if text == "" and current:
        return current

    value = settings.parse_time(text)

    if value is None:
        print("時間格式錯誤，請使用 HH:MM，例如 18:30。")

    return value


def input_text(label, current=""):

    hint = f"（目前 {current}，Enter 保留）" if current else ""

    value = input(f"{label}{hint}：").strip()

    if value == "":
        return current

    return value


def find_duplicate(subject, class_name, weekday, start_time, exclude_id=""):

    for course in get_courses(active_only=True):

        if (
            course.get("course_id") != exclude_id
            and course.get("subject") == subject
            and course.get("class_name") == class_name
            and course.get("weekday") == weekday
            and course.get("start_time") == start_time
        ):
            return course

    return None


# ==========================================
# 三、新增課程
# ==========================================

def add_course():

    print("\n========== 新增課程 ==========")

    existing_classes = sorted(({
        course.get("class_name", "") for course in get_courses()
    } | {
        student.get("class_name", "") for student in data_manager.read_data("students.csv")
    }) - {""})

    if existing_classes:
        print("目前已有班級：", "、".join(existing_classes))

    subject = input_text("科目名稱")

    if not subject:
        print("科目不可空白！")
        return

    class_name = input_text("班級名稱")

    if not class_name:
        print("班級不可空白！")
        return

    teacher_id = input_teacher()

    if teacher_id is None:
        return

    weekday = input_weekday()

    if weekday is None:
        return

    start_time = input_start_time()

    if start_time is None:
        return

    duplicate = find_duplicate(subject, class_name, weekday, start_time)

    if duplicate:
        print("已經有相同的課程：", course_detail(duplicate))
        return

    course_id = data_manager.next_id("courses.csv", "course_id", "C")

    record = {
        "course_id": course_id,
        "subject": subject,
        "class_name": class_name,
        "teacher_id": teacher_id,
        "weekday": weekday,
        "start_time": start_time,
        "status": "active"
    }

    data_manager.add_record("courses.csv", record)

    print("\n課程新增成功！")
    print(course_detail(record))

    # 方便操作：可將同班學生一次加入這門課
    classmates = [
        student for student in data_manager.read_data("students.csv")
        if student.get("class_name") == class_name
    ]

    if classmates:

        confirm = input(
            f"要將 {class_name} 的 {len(classmates)} 位學生都加入這門課嗎？（Y/N）："
        ).strip().upper()

        if confirm == "Y":

            enrollments = data_manager.read_data("enrollments.csv")

            for student in classmates:
                enrollments.append({
                    "student_id": student.get("student_id"),
                    "course_id": course_id
                })

            data_manager.write_data("enrollments.csv", enrollments)
            print(f"已加入 {len(classmates)} 位學生。")


# ==========================================
# 四、查詢課程
# ==========================================

def show_courses():

    courses = get_courses()

    print("\n========== 課程清單 ==========")

    if not courses:
        print("目前沒有課程資料。")
        return

    enrollments = data_manager.read_data("enrollments.csv")

    for course in courses:

        count = sum(
            1 for row in enrollments
            if row.get("course_id") == course.get("course_id")
        )

        print(f"{course_detail(course)} | 學生 {count} 人")


# ==========================================
# 五、修改課程
# ==========================================

def edit_course():

    print("\n========== 修改課程 ==========")

    course = choose_from_list(get_courses(), course_detail, "請選擇要修改的課程：")

    if course is None:
        return

    print("直接按 Enter 可保留原本內容。")

    subject = input_text("科目名稱", course.get("subject", ""))
    class_name = input_text("班級名稱", course.get("class_name", ""))

    teacher_id = input_teacher(course.get("teacher_id", ""))

    if teacher_id is None:
        return

    weekday = input_weekday(course.get("weekday", ""))

    if weekday is None:
        return

    start_time = input_start_time(course.get("start_time", ""))

    if start_time is None:
        return

    duplicate = find_duplicate(
        subject, class_name, weekday, start_time,
        exclude_id=course.get("course_id")
    )

    if duplicate:
        print("修改後會與其他課程重複：", course_detail(duplicate))
        return

    if weekday != course.get("weekday"):

        pending = [
            item for item in data_manager.read_data("absences.csv")
            if item.get("course_id") == course.get("course_id")
            and item.get("status") in ["pending", "booked"]
        ]

        if pending:
            print(f"※ 提醒：這門課還有 {len(pending)} 筆未完成的請假，日期仍以原本的上課日為準。")

    data_manager.update_record(
        "courses.csv",
        "course_id",
        course.get("course_id"),
        {
            "subject": subject,
            "class_name": class_name,
            "teacher_id": teacher_id,
            "weekday": weekday,
            "start_time": start_time
        }
    )

    print("課程修改成功！")


# ==========================================
# 六、停課／復課
# ==========================================

def toggle_course_status():

    print("\n========== 停課／復課 ==========")
    print("停課後：不能再登記這門課的請假，教師也不能登記新的授課內容；")
    print("已有的請假、補課預約及歷史紀錄都會保留。")

    course = choose_from_list(get_courses(), course_detail, "請選擇課程：")

    if course is None:
        return

    if course.get("status", "active") == "active":
        new_status, action = "stopped", "停課"
    else:
        new_status, action = "active", "復課"

    confirm = input(f"確定將「{course_label(course)}」{action}嗎？（Y/N）：").strip().upper()

    if confirm != "Y":
        print("已取消操作。")
        return

    data_manager.update_record(
        "courses.csv",
        "course_id",
        course.get("course_id"),
        {"status": new_status}
    )

    print(f"已{action}！")


# ==========================================
# 七、課程學生名單
# ==========================================

def show_course_students():

    course = choose_from_list(get_courses(), course_detail, "請選擇課程：")

    if course is None:
        return

    students = data_manager.lookup("students.csv", "student_id")

    student_ids = get_enrolled_student_ids(course.get("course_id"))

    print(f"\n========== {course_label(course)} 學生名單 ==========")

    if not student_ids:
        print("這門課目前沒有學生。")
        return

    for student_id in student_ids:

        student = students.get(student_id, {})

        print(
            f"{student_id} | "
            f"{student.get('name', '未知學生')} | "
            f"主要班級：{student.get('class_name', '')}"
        )

    print(f"共 {len(student_ids)} 人")


# ==========================================
# 八、課程管理選單
# ==========================================

def course_menu():

    while True:

        print("\n========== 課程管理 ==========")
        print("1. 新增課程")
        print("2. 查詢課程")
        print("3. 修改課程")
        print("4. 停課／復課")
        print("5. 查看課程學生名單")
        print("0. 返回")

        choice = input("請選擇功能：").strip()

        if choice == "1":
            add_course()

        elif choice == "2":
            show_courses()

        elif choice == "3":
            edit_course()

        elif choice == "4":
            toggle_course_status()

        elif choice == "5":
            show_course_students()

        elif choice == "0":
            break

        else:
            print("選項錯誤！")
