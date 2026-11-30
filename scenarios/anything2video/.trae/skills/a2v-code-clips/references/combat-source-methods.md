# 攻防预演方法来源与采用范围

本次定向研读真实Git源码的方法，工程与教材为独立原创；不升级MA依赖、不复制GPL执行代码、不调用其他技能，也不将归档接口移植为当前Blender API。

| 来源 | 固定commit及读取文件 | 本次采用的方法 | 边界 |
|---|---|---|---|
| [Three.js](https://github.com/mrdoob/three.js/tree/6d91309bfcf9c2779f32dd98b61fcc5415a74912) | `6d91309bfcf9c2779f32dd98b61fcc5415a74912`；`examples/jsm/animation/CCDIKSolver.js`、LICENSE | 末端/目标、局部与世界坐标、关节范围、更新世界矩阵、姿态与混合范围 | MIT；概括方法，不复制求解器或升级部署Three |
| [Blender Rigify归档](https://github.com/blender/blender-addons/tree/b42d68627734cb18af0e6f41537063984313a284) | `b42d68627734cb18af0e6f41537063984313a284`；`rigify/utils/animation.py`、`rigify/rigs/limbs/limb_rigs.py` | 弯曲方向/pole、IK/FK姿态对齐、变换保存与视觉烘焙 | GPL-2.0-or-later；只研读方法。其旧action.fcurves不移植 |

本次完整例使用独立分析式两骨几何和逐帧对象变换，不冒称调用上述CCD或Rigify。当前版本的slot/layer/channelbag按正常制作能力处理。该固定Three commit未找到MMDAnimationHelper，本次没有读到或采用它。

来源说明证明方法研读，不证明8秒工程已运行或最终打斗节奏自然。真实MA运行状态、源帧与结果另行登记。
