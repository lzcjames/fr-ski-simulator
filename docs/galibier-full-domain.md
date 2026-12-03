# Galibier-Thabor full-domain candidate

用户要求补齐第四个雪场所有雪道。官方 Valloire 页面公布约 160 km / 89 条，四个山区：Valloire Sétaz、Valloire Crey du Quart、Valmeinier Crey du Quart、Valmeinier Gros Crey。参考 https://www.valloire.com/plan-des-pistes.html 与 https://www.valmeinier.com/pratique/plan-pistes/ 。Sandonière 缆车上站参考 https://www.maurienne-tourisme.com/visiter_bouger/nouvelle-plateforme-panoramique-a-2750-metres-6636652/ (45.170044, 6.533247)，Sétaz 救援站 45.13879, 6.43936，Verneys 下站 45.145583, 6.420847。

候选统一范围 W/S/E/N = 6.413,45.128,6.541,45.196，约 10.1 × 7.6 km。原局部 config.json 保持不变；新的 full-domain.json 用同一 slug 独立构建，不能自动进入生产大厅。考虑 iPad 10 性能与现有 900,000 近景网格节点及 10 MB HTML 限额，全域首轮使用真实 IGN 10/20/60 m 输出网格（不是全域 5 m，也不降低原线上局部版精度）；之后可研究 5 m 分块。仍要求独立 IGN 点校验、无损网格编解码、原始 OSM ID，禁止虚构缺失雪道。

解除生成器原有 8 条候选计时路线数量限制（120 上限），仍以真实连通、坡度、最短长度和落差检查为准。自由滑行的雪道几何和候选计时路线是两种不同的统计。未分级的雪道或连接道仍按原规则排除并列出，不能擅自分级。piste-reference.json 是从官方运营公告的四个高山区域名称整理的对照种子，不含餐厅、PIDA 公告等，也不能等同于官方公布的 89 条；保留同名跨区项。coverage-audit.json 记录实际匹配、缺失、边界截断、未分级、同名待确认、额外 OSM 名称及缆车。名称匹配不是全长或地理连通证明。下一步依据报告逐条核对实际几何、跨山连通及所有雪道，缺失数据需来自可信来源并记录许可。不得把候选版宣传为全部 89 条已经完成。

本次构建仍使用已验证 v2.1 引擎 SHA 9e91ea326e7ffe521bc126c5bedad55c25eab063fdaefd8ff2588a2a26378cb7，不改变物理和渲染；保留 10 MB 限制和基础浏览器门禁。全域构建通过后，仍需专门验证四山区移动、缆车换乘、全域资源预算、iPad 高 DPR 及四雪场大厅，才能替换 Vercel 第四个雪场。现有线上版本保持不变。

## Full-domain build checkpoint (v2.1.1)

Run 47000559748 passed desktop, portrait, landscape and mobile lift tests; 9,044,907-byte standalone game, 83 candidate courses, 277/277 OSM piste fragments, 8/8 connection fragments, 37 lift records; 10/20/60 m grids, byte-exact domain codecs. Shared engine SHA 5addec6c10f9a975f5ec4a9601730f49602911144aa96ab0dd45ff531c6090eb. Run 47000560198 passed all four local-resort regressions with the same common engine. This does not certify all official pistes: 66 name matches, 14 alias reviews, 2 same-name sector reviews and 5 missing names; official reference count gap remains. A specific full-domain issue is Arméra (OSM way 48520886, chair_lift, oneway=no, ~5 m endpoint elevation difference) excluded by the old >20 m lift rule. The v2.1.2 transfer patch identifies the single actual cable circuit by OSM-derived id and enables both directions, with a real touch test at both stations and full-domain tablet QA. It has not yet passed. DDT Savoie open-licence piste data (https://www.data.gouv.fr/datasets/pistes-de-ski-savoie, resource f20efeda-87ed-4d33-aba7-e58ab7783a07) is being examined separately; no speculative or old GIS geometry has been added. Production remains v2.1 with the local sector.
