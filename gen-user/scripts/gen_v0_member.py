"""
生成 V0级别会员用户
"""
import time

import faker
import requests
import base64
import hashlib
import hmac

host = r"https://test-api-zeelool.xmslol.cn"
faker = faker.Faker()


def hmac_sha256_secret(payload: str, key: str) -> str:
    """
    生成 HMAC-SHA256 + Base64 签名
    :param payload: 待加密参数
    :param key: 秘钥
    :return:
    """
    digest = hmac.new(
        key.encode("utf-8"),
        payload.encode("utf-8"),
        hashlib.sha256
    ).hexdigest()

    return base64.b64encode(digest.encode("utf-8")).decode("utf-8")


def sign_payload(**kwargs):
    key = "2I6eYJBRmNL17gRaDZ3ilwphoPeEI62iDRLMAsLgD7w="

    data = kwargs
    payload_str = "".join(f"{k}{v}" for k, v in sorted(data.items()))
    raw = f"{payload_str}secret{key}"
    print(raw)
    return hmac_sha256_secret(raw, key)


def func():
    url = "/api/auth/fast_register"

    email = faker.email()
    timestamp = time.time()

    data = {
        "email": email,
        "register_path": "fast_register",
        "timestamp": timestamp,
    }

    signature = sign_payload(**data)

    data.update(signature=signature)

    resp = requests.post(url=host + url, json=data, verify=False)
    print(resp.json())
    if resp.json().get("msg") == "Register Success":
        token = resp.json()["data"]["token"]

        time.sleep(1)

        url = r"/api/customer/address"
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

        header = {
            "authorization": token
        }

        resp = requests.post(url=host + url, json=data, headers=header, verify=False)
        print(resp.json())


if __name__ == "__main__":
    func()
