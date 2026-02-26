import json
import os

import dashscope
import json5
import pymysql
from qwen_agent.agents import Assistant
from qwen_agent.gui import WebUI
from langchain_community.llms import Tongyi
from qwen_agent.tools.base import register_tool, BaseTool

DASHSCOPE_API_KEY = os.getenv('DASHSCOPE_API_KEY')
dashscope.api_key = DASHSCOPE_API_KEY
llm = Tongyi(model_name="qwen-turbo", dashscope_api_key=DASHSCOPE_API_KEY) # qwen-turbo

# 配置 LLM
llm_cfg = {
    'model': 'qwen-turbo',  # 或其他 Qwen 模型
    'model_server': 'dashscope',  # 使用 DashScope API
    'api_key': os.getenv("DASHSCOPE_API_KEY"),  # 从环境变量获取
    'generate_cfg': {
        'top_p': 0.8,
        'max_tokens': 512
    }
}

create_sql = """
    CREATE TABLE `customerinfo`  (
      `CustomerID` bigint NULL DEFAULT NULL,
      `Name` text CHARACTER SET utf8 COLLATE utf8_general_ci NULL,
      `Gender` text CHARACTER SET utf8 COLLATE utf8_general_ci NULL,
      `DateOfBirth` text CHARACTER SET utf8 COLLATE utf8_general_ci NULL,
      `IDNumber` text CHARACTER SET utf8 COLLATE utf8_general_ci NULL,
      `Address` text CHARACTER SET utf8 COLLATE utf8_general_ci NULL,
      `PhoneNumber` bigint NULL DEFAULT NULL,
      `EmailAddress` text CHARACTER SET utf8 COLLATE utf8_general_ci NULL,
      `MaritalStatus` text CHARACTER SET utf8 COLLATE utf8_general_ci NULL,
      `Occupation` text CHARACTER SET utf8 COLLATE utf8_general_ci NULL,
      `HealthStatus` text CHARACTER SET utf8 COLLATE utf8_general_ci NULL,
      `RegistrationDate` text CHARACTER SET utf8 COLLATE utf8_general_ci NULL,
      `CustomerType` text CHARACTER SET utf8 COLLATE utf8_general_ci NULL,
      `SourceOfCustomer` text CHARACTER SET utf8 COLLATE utf8_general_ci NULL,
      `CustomerStatus` text CHARACTER SET utf8 COLLATE utf8_general_ci NULL
    )
"""

system_prompt = """
你是一个AI智能助手，你可以从数据库中或者RAG中获取你需要的知识，根据这些知识，回答我的问题.
如果没有查到,你可以运用自己的知识回答问题，但是必须加上一句“我无法从数据库中找到相关知识，根据我自己的理解，可以给你一个相关的回答。”
如果需要查询数据库，可以参考以下的SQL表结构""" + create_sql

# 为每个函数创建工具类
@register_tool('answer_from_mysql')
class AnswerFromMySQL(BaseTool):
    description = '执行sql查询'
    parameters = [{
        'name': 'sql',
        'type': 'string',
        'description': '要执行的sql语句',
        'required': True
    }]

    def call(self, params: str, **kwargs) -> str:
        # 解析参数
        params = json5.loads(params)
        sql = params['sql']
        # 这里实现实际的SQL查询逻辑
        result = execute_sql(sql)
        return json.dumps({"result": result}, ensure_ascii=False)

@register_tool('get_weather')
class GetWeather(BaseTool):
    description = '调用天气api查询天气'
    parameters = [{
        'name': 'city',
        'type': 'string',
        'description': '要查询的城市',
        'required': True
    }]

    def call(self, params: str, **kwargs) -> str:
        params = json5.loads(params)
        city = params['city']
        # 调用天气API
        weather = f"{city}天气：晴朗，25℃"  # 示例
        return json.dumps({"weather": weather}, ensure_ascii=False)

def execute_sql(sql):
    print('查询数据库，SQL语句：', sql)
    db_config = {
        'host': 'localhost',  # 数据库主机地址（本地默认localhost，远程填服务器IP）
        'port': 3306,  # 数据库端口（MySQL默认3306）
        'user': 'root',  # 数据库登录用户名（如root）
        'password': 'root',  # 数据库登录密码（替换为你的实际密码）
        'database': 'life_insurance',  # 要连接的数据库名（即之前创建的Schema/数据库）
        'charset': 'utf8mb4'  # 字符集（与数据库/表保持一致，避免中文乱码）
    }
    conn = None
    cursor = None
    try:
        conn = pymysql.connect(**db_config)
        cursor = conn.cursor()
        cursor.execute(sql)
        results = cursor.fetchall()
        conn.commit()

        return results
    except Exception as e:
        # 兜底处理其他异常
        print(f"未知错误：{e}，执行的SQL：{sql}")
        return []
    finally:
        # 6. 无论是否出错，都关闭游标和连接（释放资源）
        if cursor:
            cursor.close()
        if conn:
            conn.close()

def init_agent():
    my_bot = Assistant(
        llm=llm_cfg,
        name='AI智能助手',
        description='针对用户个人日常使用的AI助手',
        system_message=system_prompt,
        function_list=['answer_from_mysql', 'get_weather'],
        files = ['F:\\文件\\Obsidian仓库\\test\\MySQL.md'],
        rag_cfg={
            'retrieval': {
                'top_k': 3
            }
        }
    )
    print('助手初始化成功！')
    return my_bot

if __name__ == '__main__':
    try:
        print('正在启动AI助手...')
        bot = init_agent()
        WebUI(bot).run()
    except Exception as e:
        print(f'AI助手启动失败：{str(e)}')