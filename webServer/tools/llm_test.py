import requests
FUND_URL =  "https://api.v3.cm/v1/responses"
API = 'sk-MQHPgxtvAKdBQxiE90A4C6A68fAc4eBe9d4b899f107fB9Fb'##这里就填你申请的API
headers = {
    "Authorization":f"Bearer {API}",
    "Content-Type": "application/json",
}
request_body = {
    "model": "gpt-5.2-2025-12-11",##这里换成你要的模型
    "temperature":0.7,
    "stream":False,
    "messages" : [
    {"role": "user", "content": "今天几号"}]##这里写对话内容就行
}
response = requests.Session().post(FUND_URL, json=request_body,headers=headers)
res = response.json()
print(res)
# print(res['content'][0])##这里正好就是openai的格式