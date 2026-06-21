import time
from rag import RagService
import streamlit as st
import config_data as config


#标题
st.title("智能客服")
st.divider()  #分隔符

if "rag" not in st.session_state:
    st.session_state["rag"] = RagService()


if "message" not in st.session_state:
    st.session_state["message"] = [{"role":"assistant","content":"你好"}]

for message in st.session_state["message"]:
    st.chat_message(message["role"]).write(message["content"])

prompt = st.chat_input()

if prompt:

    st.chat_message ("user").write(prompt)
    st.session_state["message"].append({"role":"user","content":prompt})


    ai_res_list = []

    def capture(generator,cache_list):
        for chunk in generator:
            cache_list.append(chunk)
            yield chunk


    with st.spinner("思考中"):
        res_stream =  st.session_state["rag"].chain.stream({"input":prompt},config.session_config)


        st.chat_message("assistant").write_stream(capture(res_stream,ai_res_list))
        st.session_state["message"].append({"role":"assistant","content":"".join(ai_res_list)})
