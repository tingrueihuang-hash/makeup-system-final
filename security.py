# -*- coding: utf-8 -*-

# ==========================================
# 密碼安全模組
# 密碼不再以明碼儲存，而是儲存「加鹽雜湊值」
# 格式：pbkdf2$反覆次數$鹽值$雜湊值
# ==========================================

import hashlib
import hmac
import secrets


HASH_PREFIX = "pbkdf2"
ITERATIONS = 100000


def hash_password(password):

    # 每個密碼產生一組隨機鹽值，相同密碼也會得到不同的雜湊值
    salt = secrets.token_hex(16)

    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        bytes.fromhex(salt),
        ITERATIONS
    ).hex()

    return f"{HASH_PREFIX}${ITERATIONS}${salt}${digest}"


def is_hashed(stored):

    return str(stored).startswith(HASH_PREFIX + "$")


def verify_password(password, stored):

    stored = str(stored)

    # 尚未轉換的舊資料（明碼）
    if not is_hashed(stored):
        return hmac.compare_digest(password, stored)

    try:
        _, iterations, salt, digest = stored.split("$")

        check = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            bytes.fromhex(salt),
            int(iterations)
        ).hex()

    except (ValueError, TypeError):
        return False

    return hmac.compare_digest(check, digest)
