import io, os, zipfile, shutil, tempfile
from PIL import Image, ImageDraw, ImageFont

try:
    ft_b = ImageFont.truetype("C:/Windows/Fonts/msyhbd.ttc", 14)
    ft_m = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 12)
    ft_s = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 11)
    ft_t = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 10)
except:
    ft_b = ft_m = ft_s = ft_t = ImageFont.load_default()

B = (0,0,0)
W = (255,255,255)
G6 = (217,217,217)
G8 = (232,232,232)
G5 = (191,191,191)
G4 = (150,150,150)
G3 = (89,89,89)

def draw_arch():
    img = Image.new('RGB', (500, 600), W)
    d = ImageDraw.Draw(img)
    d.rectangle([2,2,497,597], outline=B, width=1)
    def ly(y, h, t, subs):
        d.rectangle([15,y,485,y+h], fill=None, outline=B, width=1)
        d.rectangle([15,y,485,y+22], fill=G6, outline=B, width=1)
        d.text((250,y+11), t, fill=B, font=ft_m, anchor='mm')
        for txt, cx, cy in subs:
            bw=88; bh=18
            d.rectangle([cx-bw//2,cy-bh//2,cx+bw//2,cy+bh//2], fill=W, outline=B, width=1)
            d.text((cx,cy), txt, fill=B, font=ft_t, anchor='mm')
    def ar(y):
        d.line([(250,y),(250,y-8)], fill=B, width=1)
        d.polygon([(246,y-8),(250,y-13),(254,y-8)], fill=B)
    ar(480)
    ly(485,85,'基 础 设 施',[('Docker',105,527),('Nginx',220,527),('密钥加密',340,527),('限流',455,527)])
    ar(375)
    ly(380,105,'AI 接 入 层',[('LLM对话',140,432),('ASR识别',260,432),('TTS合成',380,432)])
    d.text((250,405),'Qwen3 | Kimi | DeepSeek | GLM | 千帆',fill=G3,font=ft_s,anchor='mm')
    ar(270)
    ly(275,105,'数 据 与 存 储 层',[('PostgreSQL',90,326),('pgvector',180,326),('Redis 7.2',275,326),('MinIO',370,326),('Redisson',458,326)])
    d.text((250,300),'JPA | Redis Stream | S3协议',fill=G3,font=ft_t,anchor='mm')
    ar(155)
    ly(160,115,'业 务 逻 辑 层（后端）',[('简历管理',73,220),('模拟面试',160,220),('语音面试',247,220),('知识库',334,220),('日程管理',421,220),('LLM',490,220)])
    d.text((250,185),'Spring Boot 4 · Java 21 · Spring AI 2.0',fill=G3,font=ft_t,anchor='mm')
    d.text((250,200),'SpringDoc · AOP限流 · 全局异常处理',fill=G3,font=ft_t,anchor='mm')
    ar(50)
    ly(55,105,'表 现 层（前端）',[('React 18',130,105),('TypeScript',250,105),('Tailwind',370,105),('Vite',485,105)])
    d.text((250,80),'React Router v7 · Recharts · React Virtuoso',fill=G3,font=ft_t,anchor='mm')
    for l,y in zip(['1 表现层','2 业务层','3 数据层','4 AI层','5 基础设施'],[55,160,275,380,485]):
        d.text((488,y+10),l,fill=G4,font=ft_s,anchor='mm')
    buf=io.BytesIO(); img.save(buf,'PNG'); return buf.getvalue()

def draw_func():
    img = Image.new('RGB', (500, 350), W)
    d = ImageDraw.Draw(img)
    d.rectangle([2,2,497,347], outline=B, width=1)
    d.rectangle([150,10,350,32], fill=G6, outline=B, width=1)
    d.text((250,21),'智能AI面试官平台',fill=B,font=ft_m,anchor='mm')
    mods = [
        (83,60,'1.简历管理',['多格式上传·AI评估','异步处理·PDF导出']),
        (250,60,'2.模拟面试',['10+方向·问题去重','多轮追问·评估引擎']),
        (417,60,'3.语音面试',['WebSocket实时','ASR/TTS·VAD断句']),
        (83,130,'4.知识库',['自动文档向量化','RAG增强·SSE输出']),
        (250,130,'5.面试日程',['双引擎邀请解析','日历管理·状态流转']),
        (417,130,'6.LLM供应商',['多供应商切换','密钥加密·在线测试']),
    ]
    for cx,cy,t,ds in mods:
        bx,by=cx-70,cy-22
        d.rectangle([bx,by,bx+140,by+49],fill=W,outline=B,width=1)
        d.rectangle([bx,by,bx+140,by+18],fill=G6,outline=B,width=1)
        d.text((cx,by+9),t,fill=B,font=ft_s,anchor='mm')
        d.text((cx,by+31),ds[0],fill=B,font=ft_t,anchor='mm')
        d.text((cx,by+44),ds[1],fill=B,font=ft_t,anchor='mm')
    for cx,_,_,_ in mods:
        d.line([(cx,109),(cx,200)],fill=G5,width=1)
    d.rectangle([120,205,380,240],fill=G8,outline=B,width=1)
    d.text((250,215),'统一技术支撑',fill=B,font=ft_m,anchor='mm')
    d.text((250,232),'Spring AI · pgvector · Redis Stream · WebSocket',fill=G3,font=ft_t,anchor='mm')
    buf=io.BytesIO(); img.save(buf,'PNG'); return buf.getvalue()

def draw_seq():
    img = Image.new('RGB', (600, 500), W)
    d = ImageDraw.Draw(img)
    d.rectangle([2,2,597,497], outline=B, width=1)
    parts = [(55,'求职者'),(160,'前端'),(280,'控制器'),(400,'AI服务'),(530,'数据库')]
    for x,n in parts:
        tw=len(n)*8+10
        d.rectangle([x-tw//2,10,x+tw//2,28],fill=W,outline=B,width=1)
        d.text((x,19),n,fill=B,font=ft_s,anchor='mm')
        for yy in range(28,470,8):
            if (yy//8)%2==0: d.line([(x,yy),(x,min(yy+6,470))],fill=G5,width=1)
    def ar(x1,y,x2,lb):
        d.line([(x1,y),(x2,y)],fill=B,width=1)
        if x2>x1: d.polygon([(x2,y),(x2-6,y-3),(x2-6,y+3)],fill=B)
        else: d.polygon([(x2,y),(x2+6,y-3),(x2+6,y+3)],fill=B)
        d.text(((x1+x2)//2,y-3),lb,fill=B,font=ft_t,anchor='mm')
    for x1,x2,y,lb in [(55,160,55,'选择方向'),(160,280,75,'创建会话'),(280,400,95,'生成问题'),(400,530,115,'历史去重'),(530,400,135,'返回'),(400,280,155,'返回题目'),(280,160,175,'返回'),(160,55,195,'展示')]:
        ar(x1,y,x2,lb)
    d.rectangle([55,225,230,242],fill=G8,outline=B,width=1)
    d.text((65,234),'循环：逐题→评分→追问/下一题',fill=B,font=ft_t,anchor='lm')
    for x1,x2,y,lb in [(55,160,275,'结束'),(160,280,295,'评估'),(280,400,315,'批量评估')]:
        ar(x1,y,x2,lb)
    d.rectangle([290,300,395,314],fill=G8,outline=B,width=1)
    d.text((298,307),'异步评估+汇总',fill=B,font=ft_t,anchor='lm')
    y=340
    for x1,x2,lb in [(400,530,'保存'),(530,400,'成功'),(400,280,'返回报告'),(280,160,'返回'),(160,55,'展示')]:
        ar(x1,y,x2,lb); y-=15
    d.rectangle([430,415,565,475],fill=G8,outline=B,width=1)
    d.text((498,430),'图例',fill=B,font=ft_m,anchor='mm')
    d.line([(440,448),(470,448)],fill=B,width=2)
    d.text((478,448),'请求/响应',fill=B,font=ft_t,anchor='lm')
    for xx in range(440,470,8):
        d.line([(xx,463),(min(xx+5,470),463)],fill=G5,width=1)
    d.text((478,463),'生命线',fill=B,font=ft_t,anchor='lm')
    buf=io.BytesIO(); img.save(buf,'PNG'); return buf.getvalue()

# Main
print("生成图2-1 整体架构图（黑白）..."); a=draw_arch(); print(f"  {len(a)} bytes")
print("生成图2-2 功能架构图（黑白）..."); f=draw_func(); print(f"  {len(f)} bytes")
print("生成图2-3 时序图（黑白）..."); s=draw_seq(); print(f"  {len(s)} bytes")

DOCX="软件工程专升本2501申冰凯-Web全栈开发-项目报告.docx"
T=tempfile.mkdtemp(); TD=os.path.join(T,"t.docx")
shutil.copy2(DOCX,TD)
with zipfile.ZipFile(DOCX,'r') as z: fs={n:z.read(n) for n in z.namelist()}
pm={'image2':a,'image3':f,'image4':s}
for n in list(fs.keys()):
    for ii in ['image2','image3','image4']:
        if n.endswith(f'{ii}.emf'):
            del fs[n]; fs[n.replace('.emf','.png')]=pm[ii]
            print(f"  替换 {n} -> {n.replace('.emf','.png')}")
for n in list(fs.keys()):
    if n.endswith('.xml') or n.endswith('.rels'):
        c=fs[n].decode('utf-8')
        for ii in ['image2','image3','image4']: c=c.replace(f'{ii}.emf',f'{ii}.png')
        fs[n]=c.encode('utf-8')
with zipfile.ZipFile(DOCX,'w',zipfile.ZIP_DEFLATED) as z:
    for n,d in fs.items(): z.writestr(n,d)
shutil.rmtree(T)
print("\n完成！所有图片已替换为黑白样式。")