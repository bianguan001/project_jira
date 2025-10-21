import base64
import json
import requests
from typing import Any

class CvteJira:
    def __init__(self, **kwargs: Any) -> None:
        self.ret_jsession = {"status": 0, "msg": "na", "data": {}}
        self.headers = self.jira_jsession()

    def jira_jsession(self):
        jira_name = self.base64_decode("ZW1zcW0=")
        jira_pwd = self.base64_decode("cno2UGQ4aHYzTTNXR0dO")
        url = "https://jira.cvte.com/rest/auth/1/session"
        tempHeaders = {"Accept": "application/json", "Content-Type": "application/json"}
        mydate = {"username": jira_name, "password": jira_pwd}
        try:
            res = requests.post(url, data=json.dumps(mydate), headers=tempHeaders)
            self.ret_jsession["status"] = res.status_code
            if res.status_code == 200:
                res_json = json.loads(res.content.decode())
                tempHeaders["cookie"] = "JSESSIONID=" + res_json["session"]["value"]
                return tempHeaders
            else:
                self.ret_jsession["msg"] = f"jira_jsession error{res.content.decode()}"
                return None
        except Exception as e:
            self.ret_jsession["status"] = 400
            self.ret_jsession["msg"] = f"jira_jsession error{e}"
            return None

    def base64_decode(self, text):
        return base64.b64decode(text).decode("utf-8")

    def get_jira_data(self, jql, fields):
        if self.ret_jsession["status"] != 200:
            return self.ret_jsession
        ret_data = {"status": 0, "msg": "na", "data": {}}
        startAt = 0
        
        # 如果只查询key字段，说明只是要获取总数，只请求一次
        is_count_only = (fields.strip().lower() == "key")
        max_results = 1 if is_count_only else 1000
        
        while True:
            url = f"https://jira.cvte.com/rest/api/2/search?jql={jql}&startAt={startAt}&maxResults={max_results}&fields={fields}"
            try:
                response = requests.request("GET", url, headers=self.headers)
                dict_json = json.loads(response.text)
                
                # 检查是否有错误信息
                if "errorMessages" in dict_json or "errors" in dict_json:
                    ret_data["status"] = 400
                    error_msg = dict_json.get("errorMessages", [])
                    errors = dict_json.get("errors", {})
                    ret_data["msg"] = f"JQL查询错误: {error_msg} {errors}"
                    return ret_data
                
                # 检查必要字段
                if "total" not in dict_json:
                    ret_data["status"] = 400
                    ret_data["msg"] = f"Jira返回数据格式错误: {response.text[:200]}"
                    return ret_data
                
                if startAt == 0:
                    ret_data["data"] = dict_json
                else:
                    ret_data["data"]["issues"] = ret_data["data"]["issues"] + dict_json["issues"]
                
                total = dict_json["total"]
                
                # 如果只是查总数，直接返回
                if is_count_only:
                    break
                
                # 正常分页逻辑
                if startAt + 1000 >= total or startAt >= 9000:
                    break
                startAt += 1000
            except Exception as e:
                ret_data["status"] = 400
                ret_data["msg"] = f"get_jira_data error: {e}"
                return ret_data
        return ret_data

class WeChatBot:
    def __init__(self, webhook_url):
        self.webhook_url = webhook_url
        
    def send_text(self, content):
        """发送文本消息到企业微信群"""
        data = {
            "msgtype": "text",
            "text": {
                "content": content,
                "mentioned_list": ["@all"]
            }
        }
        try:
            response = requests.post(
                self.webhook_url,
                headers={"Content-Type": "application/json"},
                data=json.dumps(data)
            )
            response.raise_for_status()
            return {"status": 0, "msg": "发送成功"}
        except Exception as e:
            return {"status": 400, "msg": f"发送失败: {str(e)}"}

if __name__ == "__main__":
    # Jira配置
    jql = "assignee  in (membersOf(dep.zjpql)) and status in (挂起审核,挂起申请)"
    jira = CvteJira()
    data_count = jira.get_jira_data(jql, "assignee")
    
    # 企业微信机器人配置 (请替换为实际的webhook地址)
    #--PQL微信群***
    WECHAT_WEBHOOK = "https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=cee52666-3a2c-405a-a538-766441e16e4d"
    
    #--调试微信群***
    #WECHAT_WEBHOOK = "https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=fb1761b0-1a79-4758-9d06-d22a93e56249"
    wechat_bot = WeChatBot(WECHAT_WEBHOOK)
    
    # 固定URL链接
    JIRA_FILTER_URL = "https://jira.cvte.com/issues/?filter=113294"
    
    if data_count["status"] == 0:
        assignee_display_names = {}
        issues = data_count["data"]["issues"]
        for issue in issues:
            assignee = issue["fields"]["assignee"]
            if assignee:
                display_name = assignee["displayName"]
                assignee_display_names[display_name] = assignee_display_names.get(display_name, 0) + 1

        # 排序并生成消息内容
        sorted_display_names = sorted(
            assignee_display_names.items(), 
            key=lambda item: item[1], 
            reverse=True
        )
        
        # 生成消息内容
        message = "Jira挂起审核问题待处理数据:\n"
        for display_name, count in sorted_display_names:
            message += f"{display_name}:{count}个\n"
        
        message += f"\n点击查看自己名下问题:{JIRA_FILTER_URL}"
        
        # 打印到控制台
        print(message)
        
        # 发送到企业微信
        result = wechat_bot.send_text(message)
        if result["status"] == 0:
            print("已成功推送到企业微信群")
        else:
            print(f"推送失败: {result['msg']}")
    else:
        error_msg = f"获取数据失败，错误信息: {data_count['msg']}"
        print(error_msg)
        wechat_bot.send_text(error_msg)