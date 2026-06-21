import json
import os
from typing import Sequence

from langchain_core.chat_history import BaseChatMessageHistory
from langchain_core.messages import BaseMessage, message_to_dict, messages_from_dict


def get_history(session_id):
    return filechatMessageHistory(session_id,"./chat_history")


class filechatMessageHistory(BaseChatMessageHistory):
    def __init__(self,session_id,storage_path):
        self.session_id = session_id
        self.storage_path = storage_path #所处的文件夹的路径

        #完整路径
        self.file_path = os.path.join(self.storage_path,self.session_id)

        #确保文件夹存在
        os.makedirs(os.path.dirname(self.file_path),exist_ok=True)

    def add_messages(self, messages: Sequence[BaseMessage]) -> None:
        all_messages=list(self.messages)   #已有的消息列表
        all_messages.extend(messages)       #新的和已有的融合成一个消息列表

        #写入文件
        #类对象写入文件 -> 一堆二进制
        #将basemessage消息转为字典，借助json以json字符串写入文件

        new_messages=[]
        for message in all_messages:
            d = message_to_dict(message)
            new_messages.append(d)
        #或者写为 new_messages = [message_to_dict(message) for message in all_messages]

        #将数据写入文件
        with open(self.file_path,'w',encoding="utf-8") as f:
            json.dump(new_messages,f)

    @property  #将改方法变成 成员属性
    def messages(self)->list[BaseMessage]:
        # 当前文件存：list[字典]
        try:
            with open(self.file_path,'r',encoding="utf-8") as f:
                messages_data=json.load(f)  #返回值是list[字典]
                return messages_from_dict(messages_data)

        except FileNotFoundError:
            return []

    def clear(self)->None:
        with open(self.file_path,'w',encoding="utf-8") as f:
            json.dump([],f)
