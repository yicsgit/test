import pandas as pd
df = pd.read_excel("源数据表.xlsx")
# 判断【现住址】是否在广东地区，如果为空则默认为n
df["是否在广东"] = df["现住址"].apply(lambda x: "n" if pd.isna(x) else "是" if "广东" in x else "否")
# # 判断【保健号】是否为空，否则新增列【数据异常记录】填入【保健号不能为空】，判断【现住址】是否为空，否则新增列【数据异常记录】填入【现住地址不能为空】
df["数据异常记录"] = ""
df["数据异常记录"] = df["保健号"].apply(lambda x: "保健号不能为空" if x is None or pd.isna(x) else "") + df["数据异常记录"]
df["数据异常记录"] = df["现住址"].apply(lambda x: "现住地址不能为空" if x is None or pd.isna(x) else "") + df["数据异常记录"]
df["数据异常记录"] = df["数据异常记录"].replace("现住地址不能为空保健号不能为空", "保健号，现住地址不能为空")
df["保健号"] = df["保健号"].apply(lambda x: str(int(x)) if pd.notna(x) else "")
df.to_excel("处理结果.xlsx", index=False)