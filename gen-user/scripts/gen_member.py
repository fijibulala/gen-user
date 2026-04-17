"""
Zeelool 测试用户生成器
用法: python gen_member.py <level> [country]
  level:   v0 / v1 / v2 / v3
  country: us / pr / ca / gb  (默认 us)

示例:
  python gen_member.py v1
  python gen_member.py v2 gb
  python gen_member.py v0 ca
"""

import sys
import time
import base64
import hashlib
import hmac

import faker as faker_module
import requests
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# ---- 配置 ----
HOST = "https://test-api-zeelool.xmslol.cn"
SKU = "ZJGP862052-01"
OPTION = {
    "od_sph": "-1.00", "os_sph": "-1.00",
    "od_cyl": "0.00",  "os_cyl": "0.00",
    "od_axis": "None", "os_axis": "None",
    "od_add": "0.00",  "os_add": "0.00",
    "pd": "64.00", "pd_l": "", "pd_r": "",
    "od_pv": "0.00", "od_bd": "",
    "os_pv": "0.00", "os_bd": "",
    "od_pv_r": "0.00", "od_bd_r": "",
    "os_pv_r": "0.00", "os_bd_r": "",
    "prescription_type": "Single Vision",
    "lens_id": "73",
    "coating_id": "0",
}

# 会员等级 → 购买数量（v0 无购买行为）
LEVEL_QTY = {"v0": 0, "v1": 1, "v2": 2, "v3": 4}

# ---- 地址库 ----
ADDRESS_PAYLOADS = {
    "us": {
        "firstname": "afasdfasf", "lastname": "sdafsadf",
        "country_id": "US", "country": "United States",
        "street": "dsfafasf", "apartment": "",
        "city": "31",
        "province": "Arizona", "province_id": "4", "region_code": "AZ",
        "postcode": "90274",
        "tel_code": "1", "tel_country": "US", "telephone": "(562)454-6465",
        "cpf": "", "default": 1,
    },
    "pr": {
        "firstname": "gdhjs", "lastname": "retredfg",
        "country_id": "PR", "country": "Puerto Rico",
        "street": "Calle Laguna 177 montesoria 1 Aguirre P.R 00704", "apartment": "",
        "city": "Salinas",
        "province": "Central Aguirre Historic District", "region_code": "",
        "postcode": "00704",
        "tel_code": "1787", "tel_country": "PR", "telephone": "888888888",
        "cpf": "", "default": 2,
    },
    "ca": {
        "firstname": "gsdgreg", "lastname": "safdsdfg",
        "country_id": "CA", "country": "Canada",
        "street": "49 Ryland Court", "apartment": "",
        "city": "Albert Bridge",
        "province": "Nova Scotia", "province_id": "71", "region_code": "NS",
        "postcode": "B1K-3E6",
        "tel_code": "1", "tel_country": "CA", "telephone": "8888888",
        "cpf": "", "default": 2,
    },
    "gb": {
        "firstname": "dfgsdgxc", "lastname": "fsdgfdgd",
        "country_id": "GB", "country": "United Kingdom",
        "street": "61 thistlewaite road Flat 2", "apartment": "",
        "city": "London",
        "province": "Hackney", "region_code": "",
        "postcode": "E50qg",
        "tel_code": "44", "tel_country": "GB", "telephone": "8888888",
        "cpf": "", "default": 2,
    },
}

faker = faker_module.Faker()


# ---- 签名 ----

def hmac_sha256_secret(payload: str, key: str) -> str:
    digest = hmac.new(
        key.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256
    ).hexdigest()
    return base64.b64encode(digest.encode("utf-8")).decode("utf-8")


def sign_payload(**kwargs) -> str:
    key = "2I6eYJBRmNL17gRaDZ3ilwphoPeEI62iDRLMAsLgD7w="
    payload_str = "".join(f"{k}{v}" for k, v in sorted(kwargs.items()))
    return hmac_sha256_secret(f"{payload_str}secret{key}", key)


# ---- 步骤 ----

def register() -> tuple[str, str]:
    """注册用户，返回 (token, email)"""
    email = faker.email()
    timestamp = time.time()
    data = {"email": email, "register_path": "fast_register", "timestamp": timestamp}
    data["signature"] = sign_payload(**data)
    resp = requests.post(HOST + "/api/auth/fast_register", json=data, verify=False)
    body = resp.json()
    print(f"[注册] {body.get('msg')} | email={email}")
    assert body.get("msg") == "Register Success", f"注册失败: {body}"
    return body["data"]["token"], email


def add_address(token: str, country: str) -> None:
    payload = ADDRESS_PAYLOADS[country]
    resp = requests.post(
        HOST + "/api/customer/address",
        json=payload,
        headers={"authorization": token},
        verify=False,
    )
    body = resp.json()
    print(f"[添加地址] {body.get('msg')} | country={country.upper()}")
    assert body.get("msg") == "success", f"添加地址失败: {body}"


def search_sku(token: str) -> int:
    resp = requests.get(
        HOST + "/api/products/search",
        params={"search": SKU, "search_type": 1},
        headers={"Authorization": token},
        verify=False,
    )
    body = resp.json()
    total = body["data"]["total"]
    print(f"[查询SKU] total={total}")
    assert total > 0, f"站点未查询到该商品: {body}"
    return body["data"]["list"][0]["id"]


def add_to_cart(token: str, sku_id: int, qty: int) -> int:
    data = {
        "currency": "USD", "product_id": sku_id, "qty": qty,
        "option": OPTION, "prescriptions_image": "", "origin_option": [],
    }
    resp = requests.post(
        HOST + "/api/cart/store", json=data,
        headers={"Authorization": token, "Content-Type": "application/json"},
        verify=False,
    )
    body = resp.json()
    print(f"[加购] {body.get('msg')} | qty={qty}")
    assert body.get("msg") == "success", f"加购失败: {body}"
    return body["data"]["cart_id"]


def get_address_id(token: str) -> int:
    resp = requests.get(
        HOST + "/api/customer/address",
        headers={"Authorization": token}, verify=False,
    )
    body = resp.json()
    addr_list = body["data"]["list"]
    assert len(addr_list) >= 1, f"地址列表为空: {body}"
    return addr_list[0]["id"]


def create_order(token: str, cart_id: int, address_id: int) -> tuple[int, str]:
    data = {
        "buy_vip": 0, "cart_ids": [cart_id], "code": "", "coupon": "",
        "currency": "USD", "freight_type": "ordinary",
        "payment_type": "paypal_express", "payment_channel": "paypal",
        "payment_method": "paypal", "point": "",
        "shipping_address_id": address_id, "billing_address_id": address_id,
        "wallet": 2, "have_member_gift": 0, "is_insurance": 2, "quote_id": "",
        "utm_info": {"pub_zl_page": "/", "pub_landing_page": "/"},
    }
    resp = requests.post(
        HOST + "/api/order/create", json=data,
        headers={"Authorization": token, "Content-Type": "application/json"},
        verify=False,
    )
    body = resp.json()
    order_no = body.get("data", {}).get("order_no")
    print(f"[创建订单] {body.get('msg')} | order_no={order_no}")
    assert body.get("msg") == "success", f"创建订单失败: {body}"
    return body["data"]["order_id"], order_no


def pay_order(token: str, order_id) -> None:
    data = {
        "order_id": str(order_id), "order_category": 0,
        "payment_method": "card",
        "encrypted_card": {
            "random_salt_value": "UXy4Cs3NqjzGhjBVXvNuR81uoQ+kVAUCv+SLscXIJYdZ034u1q2k2pTnWxYIj/F7vxg0UboM/SUmNcT+gt9fH9omkhQRQg912vtvJnaUVQDcUG3ygznSewzHC81EGSOkYtRqnmUzF7iyCrL52wdGRFIqZNQP5ttgZkTJQZnf+xTNw5uaJX946BxXpCv4vxjm8FqBA8x5bL4AtEtVa0HottF/FcIsq8PKL/1AgbjW4dhDq4xANqB4qpTJWawEOxgXtrop8fhiUjrUMNGERAorkGa7Y9+gc+BRg8824n5HP/nwDAGOS2Yb3pTCHoR3dIqfoj4SNytokNippWZoXAO1CQ==",
            "encrypted_card_param": "o+s51lAmaBaizsv6HsgNi7SdF5z6J4FwxGBNis42W6Y6vkOoyHtGqQixwyUpaItmF6aRI5ph4+w+t+AVaAkY8J4DDhGtfm0XLrPAEwVZkPU=",
            "sign": "li9IgFYeh+qbv2pqEMVho3LZEBZ/sMXElOztcaXvlP8xbNmN9g9BN/zx7BGFf3PqnjQDZ+bp6sxkeMe6PsesnMHK/JowR/kRx1JANyhtSCvn7p/A6NptP1Gp/BTBOaYZiGqVpbzXWNl1C7ntpQGlzxdMT1BWVdPQTeE8cCjqTEunTpXK9wwiurJuiyKg3AdB/X8hLjFSsqTUSs1QcDUMuv9kZebYs+yNNLL1jdsLROWsBim+eft+jIa2WQ43Wpcc1uTTZJ82L305Q9bTQ6rBdlrO8nOL5t9chNaO1HkQhXo1eUCXwEEpM9z5ZXzqmrxpmRkq9Cl+V0py4AceP9nAdg==",
            "encrypted_version": "20240904.02",
        },
        "store_card": 1,
        "browser_info": {
            "accept_header": "*/*", "color_depth": 24, "language": "zh-CN",
            "java_enabled": False, "screen_height": 1080, "screen_width": 1920,
            "time_zone_offset": "-480",
        },
        "extend": {"data-order-session-id": "NhtpdIVZZraGta5ZGmXkSSzOc2JXknfR73H8IokuQjWmgKYxTBg3xBn9qitVWDtb"},
    }
    resp = requests.post(
        HOST + "/api/pay_center/pay", json=data,
        headers={"Authorization": token, "Content-Type": "application/json"},
        verify=False,
    )
    body = resp.json()
    status = body.get("data", {}).get("status")
    print(f"[支付] status={status}")
    assert status == "processing", f"订单支付失败: {body}"


# ---- 主流程 ----

def main(level: str, country: str) -> None:
    qty = LEVEL_QTY[level]

    # 1. 注册
    token, email = register()
    time.sleep(1)

    # 2. 添加地址
    add_address(token, country)
    time.sleep(1)

    if qty == 0:
        print(f"\n[完成] V0 会员生成成功 | email={email} | country={country.upper()}")
        return

    # 3. 查询 SKU
    sku_id = search_sku(token)

    # 4. 加购
    cart_id = add_to_cart(token, sku_id, qty)

    # 5. 获取地址 ID
    address_id = get_address_id(token)

    # 6. 创建订单
    order_id, order_no = create_order(token, cart_id, address_id)
    time.sleep(1)

    # 7. 支付
    pay_order(token, order_id)

    print(f"\n[完成] {level.upper()} 会员生成成功 | email={email} | country={country.upper()} | order_no={order_no}")


if __name__ == "__main__":
    args = sys.argv[1:]

    level = (args[0].lower() if len(args) >= 1 else "v1")
    country = (args[1].lower() if len(args) >= 2 else "us")

    if level not in LEVEL_QTY:
        print(f"[错误] level 无效: {level}，可选: v0 / v1 / v2 / v3")
        sys.exit(1)

    if country not in ADDRESS_PAYLOADS:
        print(f"[错误] country 无效: {country}，可选: us / pr / ca / gb")
        sys.exit(1)

    main(level, country)
