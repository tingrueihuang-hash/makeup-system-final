# -*- coding: utf-8 -*-

# ==========================================
# 系統設定模組
# 補課時段、每時段人數上限、可預約範圍、特殊日期
# 設定存放在 data/settings.json，行政端可在系統中調整
# ==========================================

import json
import os
import re
from datetime import date

import data_manager


SETTINGS_FILE = os.path.join(data_manager.DATA_DIR, "settings.json")

DEFAULT_SETTINGS = {
    # 平日（星期一～五）補課時段
    "weekday_slots": ["18:00"],

    # 週末（星期六、日）補課時段
    "weekend_slots": ["09:00", "14:00", "18:00"],

    # 每個時段的人數上限
    "max_capacity": 10,

    # 可預約今天起幾個月內的補課
    "booking_months": 2,

    # 是否要求教師先登記授課內容才能預約補課
    "require_lesson_record": True,

    # 特殊日期，例如：
    # "2026-12-25": {"slots": [], "capacity": 0, "note": "聖誕節停止補課"}
    # slots 為空代表當天不開放補課
    "special_dates": {}
}


# ==========================================
# 一、讀取與儲存
# ==========================================

def load_settings():

    settings = json.loads(json.dumps(DEFAULT_SETTINGS))

    if os.path.exists(SETTINGS_FILE):

        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as file:
                saved = json.load(file)

            if isinstance(saved, dict):
                settings.update(saved)

        except (OSError, ValueError):
            print("系統設定檔讀取失敗，暫時使用預設值。")

    return settings


def save_settings(settings):

    os.makedirs(data_manager.DATA_DIR, exist_ok=True)

    with open(SETTINGS_FILE, "w", encoding="utf-8") as file:
        json.dump(settings, file, ensure_ascii=False, indent=2)


def ensure_settings_file():

    if not os.path.exists(SETTINGS_FILE):
        save_settings(load_settings())


# ==========================================
# 二、提供其他模組使用的查詢函式
# ==========================================

def get_slots(date_text):

    settings = load_settings()

    special = settings.get("special_dates", {}).get(date_text)

    if special is not None:
        return list(special.get("slots", []))

    if date.fromisoformat(date_text).weekday() <= 4:
        return list(settings["weekday_slots"])

    return list(settings["weekend_slots"])


def get_capacity(date_text):

    settings = load_settings()

    special = settings.get("special_dates", {}).get(date_text)

    if special is not None and special.get("capacity") not in (None, ""):
        return int(special["capacity"])

    return int(settings["max_capacity"])


def get_booking_months():

    return int(load_settings()["booking_months"])


def require_lesson_record():

    return bool(load_settings()["require_lesson_record"])


# ==========================================
# 三、輸入檢查
# ==========================================

def parse_time(text):

    text = text.strip()

    if not re.fullmatch(r"\d{1,2}:\d{2}", text):
        return None

    hour, minute = text.split(":")

    if int(hour) > 23 or int(minute) > 59:
        return None

    return f"{int(hour):02d}:{minute}"


def input_slots(label, current):

    print(f"\n目前{label}：{'、'.join(current) if current else '（不開放）'}")
    print("請輸入新的時段，多個時段用逗號分隔，例如：09:00,14:00,18:00")
    print("直接按 Enter 保留原設定；輸入 - 代表不開放補課。")

    text = input("請輸入：").strip()

    if text == "":
        return current

    if text == "-":
        return []

    slots = []

    for part in re.split(r"[,，、\s]+", text):

        if not part:
            continue

        value = parse_time(part)

        if value is None:
            print(f"時間格式錯誤：{part}（請使用 HH:MM）")
            return None

        if value not in slots:
            slots.append(value)

    return sorted(slots)


def input_positive_int(label, current, minimum=1, maximum=999):

    text = input(f"{label}（目前 {current}，Enter 保留）：").strip()

    if text == "":
        return current

    if not text.isdigit() or not (minimum <= int(text) <= maximum):
        print(f"請輸入 {minimum}～{maximum} 的整數！")
        return None

    return int(text)


# ==========================================
# 四、顯示設定
# ==========================================

def show_settings():

    settings = load_settings()

    print("\n========== 目前系統設定 ==========")
    print("平日補課時段：", "、".join(settings["weekday_slots"]) or "（不開放）")
    print("週末補課時段：", "、".join(settings["weekend_slots"]) or "（不開放）")
    print("每時段人數上限：", settings["max_capacity"], "人")
    print("可預約範圍：今天起", settings["booking_months"], "個月內")
    print(
        "須先登記授課內容才能預約：",
        "是" if settings["require_lesson_record"] else "否"
    )

    special_dates = settings.get("special_dates", {})

    print("\n特殊日期：")

    if not special_dates:
        print("  （無）")

    for date_text in sorted(special_dates):

        item = special_dates[date_text]
        slots = item.get("slots", [])
        capacity = item.get("capacity")

        print(
            f"  {date_text} | "
            f"時段：{'、'.join(slots) if slots else '不開放補課'}"
            f"{f' | 上限 {capacity} 人' if capacity not in (None, '') and slots else ''}"
            f"{' | ' + item.get('note', '') if item.get('note') else ''}"
        )


# ==========================================
# 五、特殊日期管理
# ==========================================

def add_special_date(settings):

    date_text = input("\n請輸入日期（YYYY-MM-DD）：").strip()

    try:
        date.fromisoformat(date_text)
    except ValueError:
        print("日期格式錯誤！")
        return

    print("1. 當天不開放補課（例如放假）")
    print("2. 當天使用特別的時段或人數上限")

    choice = input("請選擇：").strip()

    note = input("備註（可空白，例如：颱風假）：").strip()

    if choice == "1":

        settings["special_dates"][date_text] = {
            "slots": [],
            "capacity": 0,
            "note": note
        }

    elif choice == "2":

        weekday = date.fromisoformat(date_text).weekday()

        default_slots = (
            settings["weekday_slots"]
            if weekday <= 4
            else settings["weekend_slots"]
        )

        slots = input_slots("該日時段", default_slots)

        if slots is None:
            return

        capacity = input_positive_int(
            "該日每時段人數上限",
            settings["max_capacity"]
        )

        if capacity is None:
            return

        settings["special_dates"][date_text] = {
            "slots": slots,
            "capacity": capacity,
            "note": note
        }

    else:
        print("選項錯誤！")
        return

    save_settings(settings)
    print("特殊日期設定完成！")

    # 提醒：已有預約落在變更後不開放的時段
    affected = [
        item for item in data_manager.read_data("bookings.csv")
        if item.get("makeup_date") == date_text
        and item.get("status") == "booked"
        and item.get("makeup_time") not in settings["special_dates"][date_text]["slots"]
    ]

    if affected:
        print(f"※ 注意：這一天有 {len(affected)} 筆預約不在新的時段內，請到「補課預約管理」處理。")


def remove_special_date(settings):

    special_dates = settings.get("special_dates", {})

    if not special_dates:
        print("目前沒有特殊日期。")
        return

    dates = sorted(special_dates)

    for index, date_text in enumerate(dates, start=1):
        print(f"{index}. {date_text} {special_dates[date_text].get('note', '')}")

    print("0. 返回")

    choice = input("請選擇要刪除的特殊日期：").strip()

    if not choice.isdigit() or not (1 <= int(choice) <= len(dates)):
        return

    del special_dates[dates[int(choice) - 1]]

    save_settings(settings)
    print("已刪除，該日恢復一般設定。")


# ==========================================
# 六、系統設定選單（行政端）
# ==========================================

def settings_menu():

    while True:

        show_settings()

        print("\n========== 系統設定 ==========")
        print("1. 修改平日補課時段")
        print("2. 修改週末補課時段")
        print("3. 修改每時段人數上限")
        print("4. 修改可預約範圍（月數）")
        print("5. 切換「須先登記授課內容才能預約」")
        print("6. 新增或修改特殊日期")
        print("7. 刪除特殊日期")
        print("0. 返回")

        choice = input("請選擇功能：").strip()

        settings = load_settings()

        if choice == "1":

            slots = input_slots("平日時段", settings["weekday_slots"])

            if slots is not None:
                settings["weekday_slots"] = slots
                save_settings(settings)
                print("平日時段已更新！")

        elif choice == "2":

            slots = input_slots("週末時段", settings["weekend_slots"])

            if slots is not None:
                settings["weekend_slots"] = slots
                save_settings(settings)
                print("週末時段已更新！")

        elif choice == "3":

            value = input_positive_int("每時段人數上限", settings["max_capacity"])

            if value is not None:
                settings["max_capacity"] = value
                save_settings(settings)
                print("人數上限已更新！")

        elif choice == "4":

            value = input_positive_int(
                "可預約範圍（月）",
                settings["booking_months"],
                1,
                12
            )

            if value is not None:
                settings["booking_months"] = value
                save_settings(settings)
                print("可預約範圍已更新！")

        elif choice == "5":

            settings["require_lesson_record"] = not settings["require_lesson_record"]
            save_settings(settings)

            print(
                "已設定為：",
                "須先登記授課內容" if settings["require_lesson_record"] else "不須先登記授課內容"
            )

        elif choice == "6":

            add_special_date(settings)

        elif choice == "7":

            remove_special_date(settings)

        elif choice == "0":
            break

        else:
            print("選項錯誤！")
