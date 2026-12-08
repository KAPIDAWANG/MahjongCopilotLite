"""回归：解锁皮肤必须覆盖服务端全量皮肤表（含限定/付费皮肤）。

历史 bug：fast 模式只塞 self.characters 里的 122 个默认皮肤（sk=01），
372 个变体（含全部 8 位限定 ID，如 40011902）全被丢弃 —— 表现在用户
界面就是"限定皮肤用不了"。装扮物品是另一回事（必须全保留），这里只管皮肤。
"""
import json
import time

from liqi_proto import liqi_pb2 as pb

from game.skin_unlock import SkinUnlock


def test_fast_mode_keeps_all_skins_including_limited(tmp_path):
    s = SkinUnlock(fast_mode=True, config_path=str(tmp_path / 'cfg.json'))
    all_skins = {int(x) for x in s.max_data['skin']}
    assert any(len(str(x)) == 8 for x in all_skins), 'fixture should contain 8-digit limited skins'

    info = pb.ResFetchInfo()
    s._unlock_character_info(info.character_info)
    got = {int(x) for x in info.character_info.skins}
    assert all_skins <= got, f'missing skins: {sorted(all_skins - got)[:10]}'

    # 用户配置里选的限定皮肤也必须包含（写入配置场景）
    s.characters[20000119] = 40011902
    info2 = pb.ResFetchInfo()
    s._unlock_character_info(info2.character_info)
    assert 40011902 in info2.character_info.skins


def test_external_config_edit_takes_effect_without_restart(tmp_path):
    """外部改了 skin_unlock_config.json 后，运行中的实例必须热重读。

    历史 bug：配置只在 __init__ 时读一次，用户改了配置不重启程序就看不到
    新皮肤，误以为"皮肤没生效"。修复后基于 mtime 检测热重读。
    """
    cfg = tmp_path / 'cfg.json'
    cfg.write_text(json.dumps({'character': 200001}), encoding='utf-8')
    s = SkinUnlock(config_path=str(cfg))
    assert s.character == 200001

    # 模拟用户/脚本在外部改配置
    time.sleep(0.02)  # 确保 mtime 变化可被检测
    cfg.write_text(json.dumps({'character': 20000119,
                               'characters': {'20000119': 40011902}}), encoding='utf-8')

    s.maybe_reload_config()
    assert s.character == 20000119
    assert s.characters[20000119] == 40011902

    info = pb.ResFetchInfo()
    s._unlock_character_info(info.character_info)
    assert info.character_info.main_character_id == 20000119
