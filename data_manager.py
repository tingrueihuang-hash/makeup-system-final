
import os
import re
import csv
import shutil
from datetime import datetime

import security


# ==========================================
# 一、資料夾設定
# ==========================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
BACKUP_DIR = os.path.join(BASE_DIR, "data_backup")


# ==========================================
# 二、七個 CSV 檔案的欄位設定
# ==========================================

HEADERS = {
    "users.csv": [
        "user_id",
        "password",
        "role"
    ],

    # class_name：學生的主要班級（年級班別），實際上課科目看 enrollments.csv
    "students.csv": [
        "student_id",
        "name",
        "class_name"
    ],

    # status：active 開課中、stopped 已停課
    "courses.csv": [
        "course_id",
        "subject",
        "class_name",
        "teacher_id",
        "weekday",
        "start_time",
        "status"
    ],

    # 新增：學生選課表，一位學生可以參加多門課（含不同班級的課）
    "enrollments.csv": [
        "student_id",
        "course_id"
    ],

    "lessons.csv": [
        "lesson_id",
        "course_id",
        "lesson_date",
        "content",
        "video_name",
        "worksheet",
        "exam",
        "homework",
        "next_exam"
    ],

    "absences.csv": [
        "absence_id",
        "student_id",
        "course_id",
        "lesson_date",
        "lesson_id",
        "reason",
        "status"
    ],

    "bookings.csv": [
        "booking_id",
        "student_id",
        "absence_id",
        "makeup_date",
        "makeup_time",
        "status"
    ]
}


# ==========================================
# 三、統一的編號格式
# 管理員 A001、教師 T001、學生 S001、課程 C001、
# 授課紀錄 L001、請假 AB001、補課預約 B001
# ==========================================

ID_FIELDS = {
    "students.csv": ("student_id", "S"),
    "courses.csv": ("course_id", "C"),
    "lessons.csv": ("lesson_id", "L"),
    "absences.csv": ("absence_id", "AB"),
    "bookings.csv": ("booking_id", "B")
}

USER_PREFIX = {
    "admin": "A",
    "teacher": "T"
}


# ==========================================
# 四、取得 CSV 檔案路徑
# ==========================================

def get_file_path(filename):

    if not filename.endswith(".csv"):
        filename += ".csv"

    if filename not in HEADERS:
        raise ValueError(f"不支援的資料檔案：{filename}")

    return os.path.join(DATA_DIR, filename)


# ==========================================
# 五、讀取快取
# 檔案沒有變動時直接使用記憶體中的資料，不必每次重新讀檔
# ==========================================

_cache = {}
_initialized = False


def _file_signature(path):

    stat = os.stat(path)

    return (stat.st_mtime_ns, stat.st_size)


def _read_csv_raw(filename):

    path = os.path.join(DATA_DIR, filename)

    if not os.path.exists(path):
        return []

    signature = _file_signature(path)
    cached = _cache.get(filename)

    if cached and cached[0] == signature:
        return [dict(row) for row in cached[1]]

    with open(path, "r", encoding="utf-8-sig", newline="") as file:

        reader = csv.DictReader(file)

        rows = [dict(row) for row in reader] if reader.fieldnames else []

    _cache[filename] = (signature, rows)

    return [dict(row) for row in rows]


def _read_headers(filename):

    path = os.path.join(DATA_DIR, filename)

    if not os.path.exists(path):
        return []

    with open(path, "r", encoding="utf-8-sig", newline="") as file:
        return csv.DictReader(file).fieldnames or []


# ==========================================
# 六、建立資料夾、資料檔，並執行資料升級
# ==========================================

def ensure_data_files():

    global _initialized

    if _initialized:
        return

    _initialized = True

    os.makedirs(DATA_DIR, exist_ok=True)

    new_files = []

    for filename, headers in HEADERS.items():

        path = os.path.join(DATA_DIR, filename)

        if not os.path.exists(path):

            with open(path, "w", encoding="utf-8-sig", newline="") as file:
                csv.writer(file).writerow(headers)

            new_files.append(filename)

    # 依序檢查及升級舊版資料（已是新版格式時不會有任何變動）
    migrate_absences()
    migrate_courses()
    migrate_ids()

    if "enrollments.csv" in new_files:
        migrate_enrollments()

    migrate_passwords()


# ==========================================
# 七、資料升級前的備份（每次執行最多備份一次）
# ==========================================

_backup_done = False


def backup_data(reason):

    global _backup_done

    if _backup_done:
        return

    _backup_done = True

    folder = os.path.join(
        BACKUP_DIR,
        datetime.now().strftime("%Y%m%d_%H%M%S")
    )

    os.makedirs(folder, exist_ok=True)

    for name in os.listdir(DATA_DIR):

        source = os.path.join(DATA_DIR, name)

        if os.path.isfile(source):
            shutil.copy2(source, folder)

    print(f"※ 資料升級（{reason}）前已自動備份至：{folder}")


# ==========================================
# 八、舊版 absences.csv 資料格式遷移
# ==========================================

def migrate_absences():

    filename = "absences.csv"
    path = os.path.join(DATA_DIR, filename)

    if not os.path.exists(path):
        return

    old_headers = _read_headers(filename)
    old_rows = _read_csv_raw(filename)

    new_headers = HEADERS[filename]

    # 已經是新版格式，不需要遷移
    if old_headers == new_headers:
        return

    # 建立遷移前備份
    backup_path = path + ".pre_migration.bak"

    if not os.path.exists(backup_path):
        shutil.copy2(path, backup_path)

    lesson_lookup = {}

    for lesson in _read_csv_raw("lessons.csv"):

        lesson_id = str(lesson.get("lesson_id", "")).strip()

        if lesson_id:
            lesson_lookup[lesson_id] = lesson

    status_mapping = {
        "待補課": "pending",
        "已預約": "booked",
        "已完成": "completed",
        "已取消": "cancelled"
    }

    new_rows = []

    for old_row in old_rows:

        lesson_id = str(old_row.get("lesson_id", "")).strip()
        lesson = lesson_lookup.get(lesson_id, {})

        course_id = str(old_row.get("course_id", "")).strip() or str(lesson.get("course_id", "")).strip()
        lesson_date = str(old_row.get("lesson_date", "")).strip() or str(lesson.get("lesson_date", "")).strip()

        status = str(old_row.get("status", "pending")).strip()
        status = status_mapping.get(status, status)

        new_rows.append({
            "absence_id": old_row.get("absence_id", ""),
            "student_id": old_row.get("student_id", ""),
            "course_id": course_id,
            "lesson_date": lesson_date,
            "lesson_id": lesson_id,
            "reason": old_row.get("reason", ""),
            "status": status
        })

    write_data(filename, new_rows)


# ==========================================
# 九、課程資料整理：清除空白列、多餘空格，補上開課狀態
# ==========================================

def migrate_courses():

    filename = "courses.csv"

    rows = _read_csv_raw(filename)
    headers = _read_headers(filename)

    new_rows = []
    changed = headers != HEADERS[filename]

    for row in rows:

        clean = {
            key: str(value if value is not None else "").strip()
            for key, value in row.items()
            if key is not None
        }

        if clean != {key: (value if value is not None else "") for key, value in row.items() if key is not None}:
            changed = True

        # 整列都是空白就移除
        if not any(clean.get(field, "") for field in HEADERS[filename] if field != "status"):
            changed = True
            continue

        if clean.get("status") not in ["active", "stopped"]:
            clean["status"] = "active"
            changed = True

        new_rows.append(clean)

    if changed:
        backup_data("整理課程資料")
        write_data(filename, new_rows)


# ==========================================
# 十、統一編號格式，並同步更新所有參照
# ==========================================

def _build_id_map(old_ids, prefix):

    pattern = re.compile(rf"{prefix}\d{{3,}}")

    # 已經符合新格式的編號保持不變
    used = {value for value in old_ids if pattern.fullmatch(value)}

    id_map = {}

    for value in old_ids:

        if not value or value in id_map or pattern.fullmatch(value):
            continue

        digits = re.search(r"(\d+)$", value)
        number = int(digits.group(1)) if digits else 1

        candidate = f"{prefix}{number:03d}"

        while candidate in used:
            number += 1
            candidate = f"{prefix}{number:03d}"

        used.add(candidate)
        id_map[value] = candidate

    return id_map


def migrate_ids():

    tables = {name: _read_csv_raw(name) for name in HEADERS}

    maps = {}

    # 帳號：管理員與教師分開編號
    user_map = {}

    for role, prefix in USER_PREFIX.items():

        ids = [
            row.get("user_id", "").strip()
            for row in tables["users.csv"]
            if row.get("role", "").strip().lower() == role
        ]

        user_map.update(_build_id_map(ids, prefix))

    maps["user"] = user_map

    for filename, (field, prefix) in ID_FIELDS.items():

        ids = [row.get(field, "").strip() for row in tables[filename]]
        maps[filename] = _build_id_map(ids, prefix)

    if not any(maps.values()):
        return

    backup_data("統一編號格式")

    def convert(value, id_map):
        return id_map.get(str(value).strip(), value)

    student_map = maps["students.csv"]
    course_map = maps["courses.csv"]
    lesson_map = maps["lessons.csv"]
    absence_map = maps["absences.csv"]
    booking_map = maps["bookings.csv"]

    for row in tables["users.csv"]:
        row["user_id"] = convert(row.get("user_id", ""), user_map)

    for row in tables["students.csv"]:
        row["student_id"] = convert(row.get("student_id", ""), student_map)

    for row in tables["courses.csv"]:
        row["course_id"] = convert(row.get("course_id", ""), course_map)
        row["teacher_id"] = convert(row.get("teacher_id", ""), user_map)

    for row in tables["enrollments.csv"]:
        row["student_id"] = convert(row.get("student_id", ""), student_map)
        row["course_id"] = convert(row.get("course_id", ""), course_map)

    for row in tables["lessons.csv"]:
        row["lesson_id"] = convert(row.get("lesson_id", ""), lesson_map)
        row["course_id"] = convert(row.get("course_id", ""), course_map)

    for row in tables["absences.csv"]:
        row["absence_id"] = convert(row.get("absence_id", ""), absence_map)
        row["student_id"] = convert(row.get("student_id", ""), student_map)
        row["course_id"] = convert(row.get("course_id", ""), course_map)
        row["lesson_id"] = convert(row.get("lesson_id", ""), lesson_map)

    for row in tables["bookings.csv"]:
        row["booking_id"] = convert(row.get("booking_id", ""), booking_map)
        row["student_id"] = convert(row.get("student_id", ""), student_map)
        row["absence_id"] = convert(row.get("absence_id", ""), absence_map)

    for filename, rows in tables.items():
        write_data(filename, rows)

    # 顯示帳號變更，方便使用者以新帳號登入
    if user_map:

        print("※ 帳號編號已統一格式，請使用新帳號登入：")

        for old, new in user_map.items():
            print(f"   {old} → {new}")


# ==========================================
# 十一、建立學生選課資料：依學生班級加入該班所有課程
# ==========================================

def migrate_enrollments():

    students = _read_csv_raw("students.csv")
    courses = _read_csv_raw("courses.csv")

    rows = []

    for student in students:

        for course in courses:

            if (
                student.get("class_name", "").strip()
                and student.get("class_name", "").strip() == course.get("class_name", "").strip()
                and course.get("status", "active") == "active"
            ):

                rows.append({
                    "student_id": student.get("student_id", ""),
                    "course_id": course.get("course_id", "")
                })

    if rows:
        write_data("enrollments.csv", rows)
        print(f"※ 已依學生班級自動建立 {len(rows)} 筆選課資料。")


# ==========================================
# 十二、明碼密碼轉為雜湊值
# ==========================================

def migrate_passwords():

    users = _read_csv_raw("users.csv")

    changed = False

    for user in users:

        password = user.get("password", "")

        if password and not security.is_hashed(password):

            user["password"] = security.hash_password(password)
            changed = True

    if changed:
        backup_data("密碼加密")
        write_data("users.csv", users)
        print("※ 帳號密碼已改為加密儲存（原密碼不變，可照常登入）。")


# ==========================================
# 十三、讀取資料
# ==========================================

def read_data(filename):

    ensure_data_files()

    path = get_file_path(filename)

    return _read_csv_raw(os.path.basename(path))


# ==========================================
# 十四、寫入整份資料
# ==========================================

def write_data(filename, rows):

    if not filename.endswith(".csv"):
        filename += ".csv"

    if filename not in HEADERS:
        raise ValueError(f"不支援的資料檔案：{filename}")

    os.makedirs(DATA_DIR, exist_ok=True)

    headers = HEADERS[filename]
    path = os.path.join(DATA_DIR, filename)

    clean_rows = []

    for row in rows:

        clean_row = {}

        for header in headers:

            value = row.get(header, "")

            if value is None:
                value = ""

            clean_row[header] = str(value)

        clean_rows.append(clean_row)

    with open(path, "w", encoding="utf-8-sig", newline="") as file:

        writer = csv.DictWriter(file, fieldnames=headers)

        writer.writeheader()
        writer.writerows(clean_rows)

    # 檔案已變更，清除快取
    _cache.pop(filename, None)


# ==========================================
# 十五、新增一筆資料
# ==========================================

def add_record(filename, record):

    rows = read_data(filename)

    rows.append(record)

    write_data(filename, rows)

    return record


# ==========================================
# 十六、產生下一個編號（含字首，例如 S005、AB012）
# ==========================================

def next_id(filename, field, prefix=""):

    rows = read_data(filename)

    pattern = re.compile(rf"{prefix}(\d+)")

    max_number = 0

    for row in rows:

        match = pattern.fullmatch(str(row.get(field, "")).strip())

        if match:
            max_number = max(max_number, int(match.group(1)))

    return f"{prefix}{max_number + 1:03d}"


# ==========================================
# 十七、更新資料
# ==========================================

def update_record(filename, match_field, match_value, updates):

    rows = read_data(filename)

    updated = False

    for row in rows:

        if str(row.get(match_field, "")) == str(match_value):

            row.update(updates)
            updated = True
            break

    if updated:
        write_data(filename, rows)

    return updated


# ==========================================
# 十八、刪除資料
# ==========================================

def delete_record(filename, match_field, match_value):

    rows = read_data(filename)

    new_rows = [
        row for row in rows
        if str(row.get(match_field, "")) != str(match_value)
    ]

    if len(new_rows) == len(rows):
        return False

    write_data(filename, new_rows)

    return True


# ==========================================
# 十九、依條件搜尋資料
# ==========================================

def find_records(filename, conditions):

    rows = read_data(filename)

    results = []

    for row in rows:

        if all(str(row.get(field, "")) == str(value) for field, value in conditions.items()):
            results.append(row)

    return results


# ==========================================
# 二十、取得單筆資料
# ==========================================

def get_record(filename, match_field, match_value):

    results = find_records(filename, {match_field: match_value})

    if results:
        return results[0]

    return None


# ==========================================
# 二十一、常用對照表（減少重複讀檔）
# ==========================================

def lookup(filename, key_field):

    return {
        row.get(key_field, ""): row
        for row in read_data(filename)
    }


# ==========================================
# 二十二、確認資料檔案
# ==========================================

if __name__ == "__main__":

    ensure_data_files()

    print("資料管理模組檢查完成！")
    print("資料夾：", DATA_DIR)

    for filename in HEADERS:

        rows = read_data(filename)

        print(f"{filename}：{len(rows)} 筆資料")
