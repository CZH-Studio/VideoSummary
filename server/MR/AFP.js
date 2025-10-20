// 音频指纹(AFP)生成服务，基于WebAssembly运行时
const express = require('express');
const bodyParser = require('body-parser');
const { GenerateFP } = require('./docs/afp.js');

const app = express();
app.use(bodyParser.json({ limit: '200mb' }));

app.post('/generate_fp', async (req, res) => {
  try {
    const { samples } = req.body; // samples: [[float, float, ...], ...]
    const fps = [];
    for (const sample of samples) {
      const fp = await GenerateFP(sample); // 顺序调用，单线程安全
      fps.push(fp);
    }
    res.json({ code: 0, data: fps });
  } catch (err) {
    res.status(500).json({ code: -1, error: err.message });
  }
});

// 获取命令行参数
const args = process.argv.slice(2);
let port = 9006; // 默认端口
for (let i = 0; i < args.length; i++) {
  if (args[i].startsWith('--port=')) {
    port = parseInt(args[i].split('=')[1], 10);
  }
}

app.listen(port, () => console.log(`AFP Node server running on port ${port}`));
