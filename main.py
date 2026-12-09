# -*- coding: utf-8 -*-

import data_manager
import settings
import login
import teacher
import administration


def main():
    data_manager.ensure_data_files()
    settings.ensure_settings_file()

    print("=" * 45)
    print("補習班預約補課管理系統")
    print("=" * 45)

    while True:
        print("\n========== 系統主選單 ==========")
        print("1. 登入系統")
        print("0. 離開系統")
        print("=" * 45)

        choice = input("請選擇功能：").strip()

        if choice == "1":
            current_user = login.login()

            if current_user:
                role = current_user.get("role", "").strip().lower()

                if role == "admin":
                    print("\n歡迎進入行政管理系統！")
                    administration.administration_menu(current_user)

                elif role == "teacher":
                    print("\n歡迎進入教師管理系統！")
                    teacher.teacher_menu(current_user)

                else:
                    print("登入身分錯誤，請聯絡管理員。")

        elif choice == "0":
            print("\n感謝使用補習班預約補課管理系統！")
            print("系統已結束。")
            break

        else:
            print("選項錯誤，請重新輸入。")


if __name__ == "__main__":

    # 修正：按 Ctrl+C 或輸入結束時，友善地結束程式，而不是顯示錯誤訊息
    try:
        main()

    except (KeyboardInterrupt, EOFError):
        print("\n\n已中斷操作，系統結束。")

