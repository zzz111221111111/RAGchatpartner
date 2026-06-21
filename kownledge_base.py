import datetime
import os
import config_data as config
import hashlib
from langchain_chroma import Chroma
from langchain_community.embeddings import DashScopeEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter


def parse_md5_records() -> list[dict]:
    """解析 md5.text 为结构化列表，兼容旧格式(纯hash)和新格式(hash|filename|timestamp)"""
    records = []
    if not os.path.exists(config.md5_path):
        return records
    for line in open(config.md5_path, 'r', encoding="utf-8").readlines():
        line = line.strip()
        if not line:
            continue
        if "|" in line:
            parts = line.split("|", 2)
            records.append({
                "md5": parts[0],
                "filename": parts[1] if len(parts) > 1 else "(未知)",
                "time": parts[2] if len(parts) > 2 else "未知"
            })
        else:
            # 兼容旧格式：纯 hash
            records.append({
                "md5": line,
                "filename": "(历史记录)",
                "time": "未知"
            })
    return records


def check_md5(md5_str:str) -> bool:
    """检查传入的md5字符串是否已经被处理过（兼容新旧格式）"""
    if not os.path.exists(config.md5_path):
        open(config.md5_path,'w',encoding="utf-8").close()
        return False
    for record in parse_md5_records():
        if record["md5"] == md5_str:
            return True
    return False

def save_md5(md5_str:str, filename:str=""):
    """将传入的md5记录到文件内保存，格式: md5|filename|timestamp"""
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(config.md5_path,'a',encoding="utf-8") as f:
        f.write(f"{md5_str}|{filename}|{timestamp}\n")

def get_string_md5(input_str:str,encoding="utf-8"):
    #将传入的字符串转为md5字符串
    #将字符串转换为字节数组
    str_bytes = input_str.encode(encoding=encoding)

    #创建md5对象
    md5_obj = hashlib.md5()

    md5_obj.update(str_bytes)  #更新内容，传入即将要转换的字节数组
    md5_hex = md5_obj.hexdigest()   #得到md5的16进制字符串

    return md5_hex



class KnowledgeBaseService(object):

    def __init__(self):
        #如果文件夹不存在则创建
        os.makedirs(config.persist_directory, exist_ok=True)

        self.chroma = Chroma(
            collection_name= config.collection_name,    #数据库的表名
            embedding_function=DashScopeEmbeddings(model="text-embedding-v4"),
            persist_directory=config.persist_directory, #数据库本地存储文件夹

        )      #向量存储的实例 chroma向量库对象
        self.spliter = RecursiveCharacterTextSplitter(
            chunk_size=config.chunk_size,   #分割后的文本段的最大长度
            chunk_overlap=config.chunk_overlap,#连续文本段之间额字符重叠
            separators=config.separators,  #自然段落划分的符号
            length_function=len             #使用python自带的len函数做长度统计的依据
        )     #文本分割器的对象

    def upload_by_str(self,data:str,filename):
        #将传入的字符串向量化，存入向量数据库
        #先得到传入字符的md5值
        md5_hex = get_string_md5(data)

        if check_md5(md5_hex):
            return "[跳过]内容已存在知识库中"

        if len(data)>config.max_split_char_number :
            knowledge_chunks:list[str] = self.spliter.split_text(data)
        else:
            knowledge_chunks:list[str] = [data]

        metadatas ={
            "source":filename,
            "createtime":datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "operator":"zzc"
        }
        #加载内容到向量库中
        self.chroma.add_texts(
            knowledge_chunks,
            metadatas = [metadatas for _ in knowledge_chunks]
        )

        save_md5(md5_hex, filename)

        return "[成功载入向量库]"

    def list_files(self) -> list[dict]:
        """返回已入库文档列表"""
        return parse_md5_records()

    def delete_by_md5(self, md5_str: str) -> dict:
        """根据 MD5 删除向量库中的文档和 md5.text 中的记录"""
        # 1. 查找对应记录获取 filename
        records = parse_md5_records()
        target = None
        for r in records:
            if r["md5"] == md5_str:
                target = r
                break

        if target is None:
            return {"status": "error", "message": "文档不存在"}

        filename = target["filename"]

        # 2. 从 Chroma 删除（按 source metadata 过滤）
        try:
            self.chroma._collection.delete(where={"source": filename})
        except Exception as e:
            return {"status": "error", "message": f"向量库删除失败: {str(e)}"}

        # 3. 从 md5.text 中移除对应行
        new_records = [r for r in records if r["md5"] != md5_str]
        with open(config.md5_path, 'w', encoding="utf-8") as f:
            for r in new_records:
                f.write(f"{r['md5']}|{r['filename']}|{r['time']}\n")

        return {"status": "ok", "message": f"文档 '{filename}' 已删除"}




if __name__ == "__main__":
    service = KnowledgeBaseService()
    print(check_md5("7a8941058aaf4df5147042ce104568da"))
    print(service.upload_by_str("周杰伦", "testfile"))
