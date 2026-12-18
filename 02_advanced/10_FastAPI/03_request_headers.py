import requests

url = 'http://127.0.0.1:8000/user/info'

# 请求头，在这里放Authorization
headers = {
    'Authorization': "Bearer test_token"
}

rsp = requests.get(url=url, headers=headers)

print('状态码: ', rsp.status_code)
print('返回内容: ', rsp.json())

