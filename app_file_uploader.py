"""
基于 streamlib
当web页面元素变化 代码重新执行一遍

"""
import time
import streamlit as st
from kownledge_base import KnowledgeBaseService

st.title("知识库更新服务")

#文件上传
uploader_file = st.file_uploader(
    "请上传txt文件",
    type=['txt'],
    accept_multiple_files=False,
)

#######
if "service" not in st.session_state:
    st.session_state["service"] = KnowledgeBaseService()


if uploader_file:
    file_name = uploader_file.name
    file_type = uploader_file.type
    file_size = uploader_file.size / 1024  #kb

    st.subheader(f"文件名：{file_name}")
    st.write(f"格式：{file_type} | 大小：{file_size:.2f}kb")

    #获取文件内容 ->bytes ->decode
    text = uploader_file.getvalue().decode("utf-8")
    st.write(text)

    with st.spinner("载入知识库中....."):     #在spinner内的代码执行中会有转圈动画
        time.sleep(1)
        #调用类对象
        result = st.session_state["service"].upload_by_str(text,file_name)
        st.write(result)