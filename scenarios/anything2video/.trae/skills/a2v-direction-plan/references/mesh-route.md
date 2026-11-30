# 所有渲染器的图像→模型→消费合同

Seed3D交带纹理/PBR的GLB/OBJ等模型文件，网页展示是模型预览，不是本次已经拍好的镜头。Three及其他渲染器通常无需重建主体，但仍要导入、配置材质/尺度、布光、相机、动画并逐帧渲染。独立部件与pivot不能由一份整体网格推断；拆解需真实部件资产。官方事实依据为火山方舟3D生成文档与Three的load-gltf手册，具体模型与字段以当前真实入口为准。

默认从非Blender渲染器选择。只有用户原文明确要求本次用Blender时才允许blender_cycles/blender_eevee，相关job.spec.renderer_request给{"explicit":true,"source":"user","user_text":"请使用Blender制作本次视频"}。该原文仅为虚拟格式示例，实际任务必须保存实际用户原文；技能/教材列出Blender不构成使用要求。主片、参考、预演、QA和预览都遵守同一选择规则。

需要新实体的生产按实际资产DAG安排，不把路线写成无依赖的说明。模型制作不是renderer内部的程序几何。

```json
{
  "job_id": "generate_fan_mesh",
  "kind": "derivation",
  "method": "mesh_generation",
  "implementation": "seed3d_image_to_mesh",
  "inputs": ["fan_reference_image"],
  "outputs": ["fan_mesh"],
  "spec": {
    "reference_image_asset_id": "fan_reference_image",
    "model_id": "doubao-seed3d-2-0-260328",
    "subdivision_level": "medium",
    "file_format": "glb"
  }
}
```

这是字段片段，完整job的其余必需字段按正式schema填写。`fan_reference_image`为kind=image的已有真实图或image_generation生产图；`fan_mesh`为kind=mesh、source=planned、唯一生产者的资产。消费者不论blender_cycles、blender_eevee、three_webgl或其他renderer，都以真实mesh为inputs，spec.requires_entity_models=true、spec.mesh_asset_ids=["fan_mesh"]。图、mesh和renderer自己的outputs各自登记，depends_on由输入输出派生。已有用户模型source=existing，可按真实文件来源复用。实体参考和mesh任务可与无依赖的声音/图形生产并行，不能让消费者提前启动。

编译核精确模型、参考图kind/生产者、mesh生产者以及消费者输入。执行另核a2v.mesh-asset/1、真实task和图/ZIP/GLB哈希，renderer导入与材质贴图消费证据。不能由compile通过声称媒体生成或效果通过。拆解按独立部件资产建立自己的图与mesh job，保实际局部坐标和接点；单mesh内部结构没有资料时不推断。
