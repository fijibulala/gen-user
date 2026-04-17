"""
生成 V3 级别会员用户
流程：注册 -> 添加地址 -> 查询SKU -> 加购 -> 创建订单 -> 支付
"""

import time
import base64
import hashlib
import hmac

import faker as faker_module
import requests
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# ---- 配置区 ----
HOST = "https://test-api-zeelool.xmslol.cn"
SKU = "ZJGP862052-01"  # 替换为目标商品 SKU
QTY = 4  # 购买数量
OPTION = {
    "od_sph": "-1.00",
    "os_sph": "-1.00",
    "od_cyl": "0.00",
    "os_cyl": "0.00",
    "od_axis": "None",
    "os_axis": "None",
    "od_add": "0.00",
    "os_add": "0.00",
    "pd": "64.00",
    "pd_l": "",
    "pd_r": "",
    "od_pv": "0.00",
    "od_bd": "",
    "os_pv": "0.00",
    "os_bd": "",
    "od_pv_r": "0.00",
    "od_bd_r": "",
    "os_pv_r": "0.00",
    "os_bd_r": "",
    "prescription_type": "Single Vision",
    "lens_id": "73",
    "coating_id": "0"
}  # 商品选项，例如 {"lens_type": "1"}

faker = faker_module.Faker()


# ---- 签名工具 ----

def hmac_sha256_secret(payload: str, key: str) -> str:
    digest = hmac.new(
        key.encode("utf-8"),
        payload.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    return base64.b64encode(digest.encode("utf-8")).decode("utf-8")


def sign_payload(**kwargs) -> str:
    key = "2I6eYJBRmNL17gRaDZ3ilwphoPeEI62iDRLMAsLgD7w="
    payload_str = "".join(f"{k}{v}" for k, v in sorted(kwargs.items()))
    raw = f"{payload_str}secret{key}"
    return hmac_sha256_secret(raw, key)


# ---- 步骤函数 ----

def register() -> str:
    """注册用户，返回 token"""
    email = faker.email()
    timestamp = time.time()
    data = {
        "email": email,
        "register_path": "fast_register",
        "timestamp": timestamp,
    }
    data["signature"] = sign_payload(**data)

    resp = requests.post(HOST + "/api/auth/fast_register", json=data, verify=False)
    body = resp.json()
    print(f"[注册] {body.get('msg')} | email={email}")
    assert body.get("msg") == "Register Success", f"注册失败: {body}"
    return body["data"]["token"]


def add_address(token: str) -> None:
    """添加收货地址"""
    data = {
        "apartment": "",
        "city": "31",
        "country": "United States",
        "country_id": "US",
        "cpf": "",
        "default": 1,
        "firstname": "afasdfasf",
        "lastname": "sdafsadf",
        "postcode": "90274",
        "province": "Arizona",
        "province_id": "4",
        "region_code": "AZ",
        "tel_country": "US",
        "street": "dsfafasf",
        "tel_code": "1",
        "telephone": "(562)454-6465",
    }
    resp = requests.post(
        HOST + "/api/customer/address",
        json=data,
        headers={"authorization": token},
        verify=False,
    )
    body = resp.json()
    print(f"[添加地址] {body.get('msg')}")
    assert body.get("msg") == "success", f"添加地址失败: {body}"


def search_sku(token: str, sku: str) -> int:
    """查询站点 SKU，返回 sku_id"""
    resp = requests.get(
        HOST + "/api/products/search",
        params={"search": sku, "search_type": 1},
        headers={"Authorization": token},
        verify=False,
    )
    body = resp.json()
    total = body["data"]["total"]
    print(f"[查询SKU] total={total}")
    assert total > 0, f"站点未查询到该商品: {body}"
    return body["data"]["list"][0]["id"]


def add_to_cart(token: str, sku_id: int, qty: int, option: dict) -> int:
    """加入购物车，返回 cart_id"""
    data = {
        "currency": "USD",
        "product_id": sku_id,
        "qty": qty,
        "option": option,
        "prescriptions_image": "",
        "origin_option": [],
    }
    resp = requests.post(
        HOST + "/api/cart/store",
        json=data,
        headers={"Authorization": token, "Content-Type": "application/json"},
        verify=False,
    )
    body = resp.json()
    print(f"[加购] {body.get('msg')}")
    assert body.get("msg") == "success", f"加购失败: {body}"
    return body["data"]["cart_id"]


def get_address_id(token: str) -> int:
    """获取用户第一个地址 ID"""
    resp = requests.get(
        HOST + "/api/customer/address",
        headers={"Authorization": token},
        verify=False,
    )
    body = resp.json()
    addr_list = body["data"]["list"]
    print(f"[获取地址] 共 {len(addr_list)} 条")
    assert len(addr_list) >= 1, f"站点缺少用户地址信息: {body}"
    return addr_list[0]["id"]


def create_order(token: str, cart_id: int, address_id: int) -> tuple:
    """创建订单，返回 (order_id, order_no)"""
    data = {
        "buy_vip": 0,
        "cart_ids": [cart_id],
        "code": "",
        "coupon": "",
        "currency": "USD",
        "freight_type": "ordinary",
        "payment_type": "paypal_express",
        "payment_channel": "paypal",
        "payment_method": "paypal",
        "point": "",
        "shipping_address_id": address_id,
        "billing_address_id": address_id,
        "wallet": 2,
        "have_member_gift": 0,
        "is_insurance": 2,
        "quote_id": "",
        "utm_info": {
            "pub_zl_page": "/",
            "pub_landing_page": "/",
        },
    }
    resp = requests.post(
        HOST + "/api/order/create",
        json=data,
        headers={"Authorization": token, "Content-Type": "application/json"},
        verify=False,
    )
    body = resp.json()
    order_no = body.get("data", {}).get("order_no")
    print(f"[创建订单] {body.get('msg')} | order_no={order_no}")
    assert body.get("msg") == "success", f"创建订单失败: {body}"
    return body["data"]["order_id"], order_no


def pay_order(token: str, order_id) -> None:
    """支付订单（使用测试卡信息）"""
    data = {
        "order_id": str(order_id),
        "order_category": 0,
        "payment_method": "card",
        "encrypted_card": {
            "random_salt_value": "UXy4Cs3NqjzGhjBVXvNuR81uoQ+kVAUCv+SLscXIJYdZ034u1q2k2pTnWxYIj/F7vxg0UboM/SUmNcT+gt9fH9omkhQRQg912vtvJnaUVQDcUG3ygznSewzHC81EGSOkYtRqnmUzF7iyCrL52wdGRFIqZNQP5ttgZkTJQZnf+xTNw5uaJX946BxXpCv4vxjm8FqBA8x5bL4AtEtVa0HottF/FcIsq8PKL/1AgbjW4dhDq4xANqB4qpTJWawEOxgXtrop8fhiUjrUMNGERAorkGa7Y9+gc+BRg8824n5HP/nwDAGOS2Yb3pTCHoR3dIqfoj4SNytokNippWZoXAO1CQ==",
            "encrypted_card_param": "o+s51lAmaBaizsv6HsgNi7SdF5z6J4FwxGBNis42W6Y6vkOoyHtGqQixwyUpaItmF6aRI5ph4+w+t+AVaAkY8J4DDhGtfm0XLrPAEwVZkPU=",
            "sign": "li9IgFYeh+qbv2pqEMVho3LZEBZ/sMXElOztcaXvlP8xbNmN9g9BN/zx7BGFf3PqnjQDZ+bp6sxkeMe6PsesnMHK/JowR/kRx1JANyhtSCvn7p/A6NptP1Gp/BTBOaYZiGqVpbzXWNl1C7ntpQGlzxdMT1BWVdPQTeE8cCjqTEunTpXK9wwiurJuiyKg3AdB/X8hLjFSsqTUSs1QcDUMuv9kZebYs+yNNLL1jdsLROWsBim+eft+jIa2WQ43Wpcc1uTTZJ82L305Q9bTQ6rBdlrO8nOL5t9chNaO1HkQhXo1eUCXwEEpM9z5ZXzqmrxpmRkq9Cl+V0py4AceP9nAdg==",
            "encrypted_version": "20240904.02",
        },
        "store_card": 1,
        "browser_info": {
            "accept_header": "*/*",
            "color_depth": 24,
            "language": "zh-CN",
            "java_enabled": False,
            "screen_height": 1080,
            "screen_width": 1920,
            "time_zone_offset": "-480",
        },
        "extend": {
            "data-order-session-id": "NhtpdIVZZraGta5ZGmXkSSzOc2JXknfR73H8IokuQjWmgKYxTBg3xBn9qitVWDtb"
        },
    }
    resp = requests.post(
        HOST + "/api/pay_center/pay",
        json=data,
        headers={"Authorization": token, "Content-Type": "application/json"},
        verify=False,
    )
    body = resp.json()
    status = body.get("data", {}).get("status")
    print(f"[支付] status={status}")
    assert status == "processing", f"订单支付失败: {body}"


# ---- 主流程 ----

def main():
    # 1. 注册
    token = register()
    time.sleep(1)

    # 2. 添加地址
    add_address(token)
    time.sleep(1)

    # 3. 查询 SKU -> sku_id
    sku_id = search_sku(token, SKU)

    # 4. 加入购物车 -> cart_id
    cart_id = add_to_cart(token, sku_id, QTY, OPTION)

    # 5. 获取地址 ID
    address_id = get_address_id(token)

    # 6. 创建订单 -> order_id, order_no
    order_id, order_no = create_order(token, cart_id, address_id)
    time.sleep(1)

    # 7. 支付
    pay_order(token, order_id)

    print(f"\n[完成] V3 会员生成成功，order_no={order_no}")


if __name__ == "__main__":
    main()
