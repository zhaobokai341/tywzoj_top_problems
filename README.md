# tyezoj.top 2026年 题库存档

这里记录着在2026年7月21日tywzoj.top（五中学校）题库，题库默认不对外开放，需要登录才能看题库，经题库泄漏后，及时收取的的2904道题库的概述和详情

这里是tywzoj.top的官网截图：

![截图](tywz_official_website.png)

## 为什么选取这里的题库：
我看题库里面题，质量都挺高，不仅有网上搜集的题库，也有很多小/初中生做的各种有趣的题库，在这里，你可能能见到许多你没见到的题库。

## 适合什么样的人群：
适合参加NOI/NOIP，参加编程竞赛的小/中学生，编程初学者和有一定基础的同学。

## 项目结构：
- images/ 题库所需要的图片
- result/ 题库原始网页和内容
- templates/ 前端文件
- app.py web文件
- problem_summary.json 题目概述
- problems.json 题目详情
- README.md 说明文档

想直观看到网站题库，可以运行
```shell
python app.py
```
注，需要安装Python和第三方库
```shell
pip install flask
```

他会开启一个5000端口，让你不仅能查看题库，还能对题库进行管理