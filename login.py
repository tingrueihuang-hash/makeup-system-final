
import getpass
import warnings

import data_manager
import security


# 連續輸入錯誤幾次後返回主選單
MAX_LOGIN_ATTEMPTS = 5


# ==========================================
# 新增、隱藏式密碼輸入
# ==========================================

def input_password(prompt):

    # 使用 getpass，輸入密碼時畫面不會顯示文字
    # 若執行環境不支援（例如部分編輯器），會自動改用一般輸入
    with warnings.catch_warnings():

        warnings.simplefilter("ignore")

        try:
            return getpass.getpass(prompt).strip()

        except Exception:
            return input(prompt).strip()


# ==========================================
# 一、帳號登入
# ==========================================

def authenticate(username, password):

    users = data_manager.read_data("users.csv")

    for user in users:

        if (
            user.get("user_id") == username
            and security.verify_password(password, user.get("password", ""))
        ):

            role = user.get("role", "").strip().lower()

            if role not in ["admin", "teacher"]:
                return None

            return {
                "user_id": user["user_id"],
                "role": role
            }

    return None


# ==========================================
# 二、登入畫面
# ==========================================

def login():

    print("\n========== 補習班預約補課管理系統 ==========")
    print("（帳號輸入 0 可返回主選單）")

    failed = 0

    while True:

        username = input("請輸入帳號：").strip()

        # 修正：原本打錯帳號密碼會無限要求重新輸入，無法離開
        if username == "0":
            print("已返回主選單。")
            return None

        if not username:
            print("帳號不可空白！\n")
            continue

        password = input_password("請輸入密碼：")

        user = authenticate(username, password)

        if user:

            print("\n登入成功！")

            if user["role"] == "admin":
                print("登入身分：行政端")
            else:
                print("登入身分：教師端")

            return user

        failed += 1

        print("\n帳號或密碼錯誤，或帳號身分不正確。")

        if failed >= MAX_LOGIN_ATTEMPTS:
            print(f"已連續錯誤 {MAX_LOGIN_ATTEMPTS} 次，返回主選單。")
            return None

        print(f"請重新輸入。（剩餘 {MAX_LOGIN_ATTEMPTS - failed} 次）\n")


# ==========================================
# 三、產生帳號編號
# ==========================================

def generate_user_id(role):

    # 統一格式：管理員 A001、教師 T001
    prefix = data_manager.USER_PREFIX.get(role, "T")

    return data_manager.next_id("users.csv", "user_id", prefix)


# ==========================================
# 四、新增帳號
# ==========================================

def add_user():

    print("\n========== 新增帳號 ==========")
    print("1. 行政端")
    print("2. 教師端")

    choice = input("請選擇帳號身分：").strip()

    if choice == "1":
        role = "admin"

    elif choice == "2":
        role = "teacher"

    else:
        print("選項錯誤！")
        return

    password = input_password("請設定初始密碼：")

    if not password:
        print("密碼不可空白！")
        return

    user_id = generate_user_id(role)

    record = {
        "user_id": user_id,
        "password": security.hash_password(password),
        "role": role
    }

    data_manager.add_record(
        "users.csv",
        record
    )

    print("\n帳號新增成功！")
    print("帳號編號：", user_id)

    if role == "admin":
        print("帳號身分：行政端")
    else:
        print("帳號身分：教師端")


# ==========================================
# 五、查詢所有帳號
# ==========================================

def list_users():

    users = data_manager.read_data("users.csv")

    print("\n========== 帳號清單 ==========")

    if not users:
        print("目前沒有任何帳號。")
        return

    for user in users:

        role_name = (
            "行政端"
            if user.get("role") == "admin"
            else "教師端"
        )

        print(
            f"帳號：{user.get('user_id')} "
            f"| 身分：{role_name}"
        )

    print("==============================")


# ==========================================
# 六、修改自己的密碼
# ==========================================

def change_password(current_user):

    print("\n========== 修改密碼 ==========")

    user_id = current_user["user_id"]

    users = data_manager.read_data("users.csv")

    target_user = None

    for user in users:

        if user.get("user_id") == user_id:
            target_user = user
            break

    if target_user is None:
        print("找不到目前登入的帳號。")
        return

    old_password = input_password("請輸入原密碼：")

    if not security.verify_password(old_password, target_user.get("password", "")):
        print("原密碼錯誤！")
        return

    new_password = input_password("請輸入新密碼：")

    if not new_password:
        print("新密碼不可空白！")
        return

    confirm_password = input_password("請再次輸入新密碼：")

    if new_password != confirm_password:
        print("兩次輸入的密碼不一致！")
        return

    success = data_manager.update_record(
        "users.csv",
        "user_id",
        user_id,
        {"password": security.hash_password(new_password)}
    )

    if success:
        print("密碼修改成功！")
    else:
        print("密碼修改失敗！")


# ==========================================
# 七、行政端重設其他帳號密碼
# ==========================================

def reset_user_password():

    print("\n========== 重設帳號密碼 ==========")

    user_id = input("請輸入要重設的帳號：").strip()

    users = data_manager.read_data("users.csv")

    target_user = None

    for user in users:

        if user.get("user_id") == user_id:
            target_user = user
            break

    if target_user is None:
        print("找不到此帳號！")
        return

    new_password = input_password("請輸入新密碼：")

    if not new_password:
        print("密碼不可空白！")
        return

    confirm_password = input_password("請再次輸入新密碼：")

    if new_password != confirm_password:
        print("兩次輸入的密碼不一致！")
        return

    success = data_manager.update_record(
        "users.csv",
        "user_id",
        user_id,
        {"password": security.hash_password(new_password)}
    )

    if success:
        print("密碼重設成功！")
    else:
        print("密碼重設失敗！")


# ==========================================
# 八、行政端帳號管理選單
# ==========================================

def manage_accounts(current_user):

    if current_user.get("role") != "admin":
        print("只有行政端可以管理帳號！")
        return

    while True:

        print("\n========== 帳號管理 ==========")
        print("1. 新增帳號")
        print("2. 查詢帳號")
        print("3. 重設其他帳號密碼")
        print("0. 返回上一頁")

        choice = input("請選擇功能：").strip()

        if choice == "1":
            add_user()

        elif choice == "2":
            list_users()

        elif choice == "3":
            reset_user_password()

        elif choice == "0":
            break

        else:
            print("選項錯誤，請重新輸入。")


# ==========================================
# 九、測試登入模組
# ==========================================

if __name__ == "__main__":

    data_manager.ensure_data_files()

    print("登入模組測試")
    print("目前系統只支援 admin 和 teacher 兩種身分。")

    user = login()

    if user:

        print("\n目前登入帳號：", user["user_id"])
        print("目前登入身分：", user["role"])

        while True:

            print("\n1. 修改自己的密碼")

            if user["role"] == "admin":
                print("2. 管理帳號")

            print("0. 登出")

            choice = input("請選擇功能：").strip()

            if choice == "1":
                change_password(user)

            elif choice == "2" and user["role"] == "admin":
                manage_accounts(user)

            elif choice == "0":
                print("已登出。")
                break

            else:
                print("選項錯誤！")

