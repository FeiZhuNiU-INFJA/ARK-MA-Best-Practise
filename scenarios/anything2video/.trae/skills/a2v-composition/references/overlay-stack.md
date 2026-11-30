# 透明叠层合成合同

叠层合成结果进入最终字幕与混音时，使用本技能encode_final正常入口及final-encode合同。有声终片不照搬无声代码片段的-frames:v编码命令；底片/图层帧数已明确，终片仍须完整写出音频。图层技术通过不能免除最终声音覆盖与主声混入核验。

完整源包输入可用frame_manifest_paths数组登记主画面与各图层真实清单，原frame_manifest_path保持兼容。多清单在source-frames.zip分别命名source-N，避免不同层000000.png同名冲突。include_paths同时含本次叠层工程、图像/字体副本、轨迹、spec、stack与合成回执；这些全部留内部source。图层改变后最终核验与归档引用当前成片。

纳入源包的捕获回执与源帧清单必须全部登记到打包输入，保留版本同样登记，遗漏清单不能标complete。source_frame_inventory是正常package-result与source/index.json的共同实测记录；外部归档存储按archive_storage与archives[].path消费，不猜内部source.zip位置。

`a2v.overlay-stack/1`给base_video、base_sha256、canvas(width,height,fps,count)与layers。每层给layer_id、frame_manifest、manifest_sha256、source_local_frames、target_frames、z_order。源清单为`a2v.source-frames/1`、pixel_mode=RGBA、alpha_mode=straight，local_frame从0连续，逐帧path与sha256真实有效。内置入口只支持同尺寸同fps，源窗与目标窗帧长一致；坐标/缩放/轨迹已绘进RGBA，不在合成时猜位置。

层的正常制作回执给实际result_path/result_sha256、frame_manifest/frame_manifest_sha256。合成从这些字段取真实结果与源清单，stack.manifest_sha256绑定该实际清单hash；不能从`a2v.overlay-result/1`拼`overlay-result.json`或根据layer_id推算结果目录。实测轨迹同样按生产回执的track_path/track_sha256消费，源包保实际回执及所指文件。

合成入口`apply_overlays.py`完成回执给`result_path`（实际结果JSON）、`output`（实际视频）与`sha256`（该视频hash）。读取结果用该回执`result_path`，最终字幕/混音用`output`，归档保两者；`a2v.overlay-composition/1`只是contract_version，不能拼成`overlay-composition.json`。后台返回accepted尚未给合成结果时，等完成通知后用原task_id取回完成回执；不要抢读未来文件或因读取错误重启合成。输入发生实际变化时保旧受理任务与结果，当前依赖绑定更新后明确选当前版本。

轨迹由全片测量选窗时，同保measurement_path/measurement_sha256及源segment；层的实际目标范围须与底片使用映射一致，合成只消费生产后更新的范围。测量只证明技术点可见运动，不在合成回执中升级为商品身份或视觉贴合结论。

FFmpeg按setpts对齐层的目标起点，overlay用shortest=0、eof_action=pass、repeatlast=0及半开时间窗；只映射底片音轨并copy。逐层normal over按z_order，层ID和z序均唯一。全片层target=[0,total)，局部层在窗口外没有叠加；短层不改变底片长。最后视频真实规格、完整解码与音频packet hash均记录在`a2v.overlay-composition/1`。窗口与透明像素检查属于技术检查，不声称美学或语义贴合已验收。

导演layer的protected_regions使用全局成片帧，制作spec使用局部帧，调用者交接时明确转换。两处protected_regions[].frames均为`{"start":整数,"end":整数}`对象，rect_px才是四元素坐标数组；全局`{"start":2100,"end":2400}`在起点2100的层中转为局部`{"start":0,"end":300}`。字幕通常在叠层之后合成，字幕区保护由制作清alpha落实；不能把最终字幕盖住图层当保护证据。图片、字体、轨迹与底片真实源均在本任务source保留，源包须包含叠层规格、RGBA清单、帧、轨迹、stack、正常入口源码与回执。
