# 视频理解工具 By 胜胜
## 模型工具链
1. 用户上传视频数据到服务器后，首先使用ffmpeg工具提取视频中的音频，保存为mp3格式；如果音频提取失败，则直接执行步骤6；
2. 使用ASR识别音频中的文字；
3. 将ASR识别结果交付给LLM进行更正，同时判断ASR结果是否具有意义，若无意义，比如在歌曲中识别到的某些零散的文字，则直接执行步骤6；
4. 将更正后的结果呈现给用户，并再次交付给LLM进行内容总结，将总结结果呈现给用户；
5. 使用MR识别音乐；
6. 使用VLM分析画面信息。

语音识别（ASR）：[Faster-Whisper-Large-v3](https://github.com/SYSTRAN/faster-whisper)  
大语言模型（LLM）：[Qwen3-30B-A3B-Instruct-2507](https://huggingface.co/Qwen/Qwen3-30B-A3B-Instruct-2507)  
视觉语言模型（VLM）：[VideoLLaMA3-7B](https://huggingface.co/DAMO-NLP-SG/VideoLLaMA3-7B)  
## 效果
1. 含有清晰语音的视频
![含有清晰语音的视频](./images/has%20vocal.png)
2. 不含清晰语音的视频
![不含清晰语音的视频](./images/no%20vocal.png)
## 项目特色
1. 使用LLM结合上下文更正ASR结果，语音转文字结果更准确
2. 当音频模态失效时，可以使用视频模态辅助识别
3. 包含音频识别功能（MR），功能更全面
## 快速启动
下载三个模型，其中VideoLLaMA3-7B存在某些源代码需要改动的问题  
启动`main.py`，端口9000~9006将被使用
## 条件
存储：$\ge 75$ GB  
显存：$\ge 4 \times 24$ GB
## 项目结构
1. 端口9000：Vue+Typescript前端
2. 端口9001：Fastapi+Python后端，处理业务逻辑
3. 端口9002：LLM后端
4. 端口9003：VLM后端
5. 端口9004：ASR后端
6. 端口9005：MR后端
7. 端口9006：音频指纹提取后端，其结果供MR使用
