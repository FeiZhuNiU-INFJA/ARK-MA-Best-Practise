# 保历史字节，发布当前版本

正常final发布沿用SKILL列出的全部必填参数。草稿经过多次尝试仍未达效果目标时，选主控交接的当前最佳版本继续全部后续制作，不再卡在该阶段；完成字幕、特效图层、声音、整片末处理、技术核验、源包和发布后，再交给用户看。技术、来源及源包通过时增加`--quality-note <实际差距>`，可见文件仍为当前final.mp4，回执creative_status=partial；不把技术通过称为效果验收。

`publish_delivery.py`与`publish_draft.py`会读取本任务source/results/composition中的实际visible回执。跨任务的上一轮发布显式重复传`--previous-publication <本Session授权工作区里的真实发布回执>`，不搜索其他任务。它们先核旧输出真实路径、bytes/hash与回执，备份到当前任务source/history/publication/<新版本>，保存迁移证据，再退役不属于本次声明集合的旧draft、旧播放版或归档分片。当前声明目标的旧文件也先保字节再覆盖；未知非声明条目没有回执时保持原位并报真实错误，不能批量清空outputs。平台.staging保留，真实source归档目录仍按已有边界处理。

这样draft可继续制作并晋级final，上一轮大片的final-feishu也可在本轮小片发布时保历史后退役；旧回执不改写，当前回执绑定当前视频字节。本次效果、字幕或声音改变后重新做末处理/核验/源包，不能以迁移回执替代技术证据。

只有真实技术故障无法修复且全部可行后续处理已经执行后，才用`publish_draft.py --task-dir <内部根> --delivery-dir <授权可见根> --video <当前真实可播放draft> --reason <实际未完成项> --version <新版本>`，必要时加previous-publication；它不授予final资格。不能因为草稿效果欠佳而在后续处理前调用此入口结束交付。正常技术通过后用publish_delivery及quality-note完成可见成片发布，回复当前成片display路径与完整sha256。
