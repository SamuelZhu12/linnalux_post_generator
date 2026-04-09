# Luxury Poster Generator

上传库存 Excel，生成二奢风格海报 JPG。

## 本地运行

```bash
python3 -m pip install -r requirements.txt
python3 make_inventory_excel.py
python3 generate_poster_from_excel.py
```

## Vercel 应用结构

- `index.html`: 上传页面
- `styles.css`: 页面样式
- `app.js`: 上传与结果预览逻辑
- `api/index.py`: FastAPI 上传接口
- `generate_poster_from_excel.py`: 海报生成逻辑
- `poster_tools.py`: Excel 模板与数据读取

## Vercel 部署

```bash
vercel
```

部署后：

1. 打开首页
2. 上传 `.xlsx`
3. 等待返回海报 JPG

## Excel 字段

- `品牌名`
- `款式名称`
- `颜色`
- `Size`
- `Leather / 材质`
- `扣件颜色`
- `成色`
- `Set / 配件`
- `Serial / Stamp`
- `批发价`
- `图片路径`
- `是否售罄`（填 `yes` 时海报对应商品会加售罄标识并置灰）
- `备注`

`new_arrival_inventory.xlsx` 默认已包含 `是否售罄` 列，无需使用单独的 demo 模板文件。

## 图片路径说明

- 本地脚本支持相对路径，例如 `output/bag_excel/images/01_chanel.jpg`
- Vercel 线上建议使用公网图片 URL，例如 `https://.../bag.jpg`
