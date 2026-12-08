"""回归测试：mitm 改包在 WebSocketMessage 无 flow_id 时仍须生效。

mitmproxy 新版本的 WebSocketMessage 没有 .flow_id，旧代码直接读 msg.flow_id
会抛 AttributeError 并被 except 吞掉，导致所有全皮肤改包静默失效。
"""
import sys
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import liqi
import mitm


class _FakeFlow:
    def __init__(self, flow_id):
        self.id = flow_id


class _FakeMsg:
    """模拟真实 mitmproxy WebSocketMessage：没有 flow_id 属性。"""
    def __init__(self, content, from_client):
        self.content = content
        self.from_client = from_client
        self.dropped = False

    def drop(self):
        self.dropped = True


class _FakeUnlock:
    """记录 modify 是否被调用，并返回一个可辨认的新内容。"""
    def __init__(self):
        self.calls = []

    def modify(self, content, from_client, res_type_map, flow_id=None):
        self.calls.append((content, from_client, flow_id))
        return content, True, False


def _make_interceptor():
    # 绕过 __init__ 里起的 mitm/liqi 依赖，只构造改包所需的字段
    obj = mitm.WSDataInterceptor.__new__(mitm.WSDataInterceptor)
    obj.skin_unlock_enabled = True
    obj.skin_unlock = _FakeUnlock()
    obj._liqi_proto = types.SimpleNamespace(res_type={})
    return obj


def test_apply_skin_unlock_without_msg_flow_id():
    """WebSocketMessage 没有 flow_id 时，应使用 flow.id，改包必须执行。"""
    interceptor = _make_interceptor()
    flow = _FakeFlow('flow-abc')
    # NOTIFY (0x01) 首字节合法，能进入改包路径；伪造一段非空内容
    msg = _FakeMsg(bytes([liqi.MsgType.NOTIFY.value, 0x00]), from_client=False)
    interceptor._apply_skin_unlock(flow, msg)
    assert interceptor.skin_unlock.calls, "modify() 必须被调用，否则皮肤永远不会生效"
    assert interceptor.skin_unlock.calls[0][2] == 'flow-abc', "flow_id 应回退到 flow.id"


def test_apply_skin_unlock_prefers_msg_flow_id_when_present():
    """若某些版本提供了 msg.flow_id，则优先使用它。"""
    interceptor = _make_interceptor()
    flow = _FakeFlow('flow-from-connection')
    msg = _FakeMsg(bytes([liqi.MsgType.NOTIFY.value, 0x00]), from_client=False)
    msg.flow_id = 'flow-from-message'
    interceptor._apply_skin_unlock(flow, msg)
    assert interceptor.skin_unlock.calls[0][2] == 'flow-from-message'


def test_apply_skin_unlock_disabled_is_noop():
    interceptor = _make_interceptor()
    interceptor.skin_unlock_enabled = False
    flow = _FakeFlow('flow-abc')
    msg = _FakeMsg(bytes([liqi.MsgType.NOTIFY.value, 0x00]), from_client=False)
    interceptor._apply_skin_unlock(flow, msg)
    assert interceptor.skin_unlock.calls == []
