"""Constants for the York IEZ integration."""

DOMAIN = "york_iez"
TITLE = "York IEZ 公建云"

# ---------------------------------------------------------------- API 配置

API_BASE: str = "https://1app.hicloud.hisensehitachi.com"
API_KEY: str = "61PdDpLyYzpctYwwVpbHRb2"
APP_ID: str = "com.hisensehitachi.iyes2"
APP_TAG: str = "V1"
APP_VERSION: str = "1.8.2.260807104325_release"
DEFAULT_OS: str = "Android"
DEFAULT_LOCALE: str = "zh_CN"

# ---------------------------------------------------------------- 登录

LOGIN_PATH = "/login"

# ---------------------------------------------------------------- 接口路径

PATH_STATUS = "/api/appstatus/homes/{home_id}/status"
PATH_ONLINE = "/api/appcontrol/cmds/multiOnlineStatus"
PATH_CONTROL = "/api/appcontrol/cmds/multiIuOuCtrl"
PATH_SMARTS = "/api/apptimer/homes/{home_id}/smarts"
PATH_SMART_DETAIL = "/api/apptimer/homes/{home_id}/smarts/{smart_id}"
PATH_DEVICE_LIST = "/api/apphome/homes/homeList/deviceList"
PATH_HOME_DETAIL = "/api/apphome/homes/{home_id}"
PATH_USER_HOMES = "/api/apphome/users/{user_id}/homes"

# ---------------------------------------------------------------- 设备常量

IEZ_DEVICE_TYPE = "3"
IEZ_BRAND = "3"

# 单设备控制的 ctrlType（App 的 SINGLE_CONTROL）
CTRL_TYPE_SINGLE = "YO420"

# ---------------------------------------------------------------- 模式编码
# ★★★ 上报码 和 下发码 是两套，别混（2026-12-21/22 实机逐条下发 + 回读确认）
#
# 上报 iu29Mode（status 回读 / 设备运行时）：
#   1 = 制冷
#   2 = 除湿 / 净化   （App 里两个入口、上报同一个码 → HA 合并成 dry）
#   3 = 送风（iu42Bit0=iu42Bit1=0）  或者  地暖 / 送风+地暖（Bit0=Bit1=1）
#   4 = 制热（Bit0=Bit1=0）          或者  制热+地暖（Bit0=Bit1=1）
#   叠加地暖只体现在 iu42Bit0/iu42Bit1 两个位上（成对为 1）：
#     地暖=3+位、除湿+地暖=2+位、制热+地暖=4+位
#
# 下发 ctrlJson.mode（multiIuOuCtrl）实测对照表（每条都下发并回读）：
#   下发  1 → 上报 1 / Bit 0,0   制冷
#   下发  2 → 上报 2 / Bit 0,0   除湿
#   下发  3 → 上报 3 / Bit 0,0   送风
#   下发  4 → 上报 4 / Bit 0,0   制热
#   下发 16 → 上报 3 / Bit 1,1   地暖（＝送风+地暖，同一件事）
#   下发 17 → 上报 2 / Bit 1,1   除湿+地暖
#   下发 18 → 上报 4 / Bit 1,1   制热+地暖
#   ⚠️ 8 / 19 / 20 都是无效值：云端回 code=200「处理成功」，设备一动不动。
#   ⚠️ 「送风+地暖」没有独立码（= 单独地暖）；「制冷+地暖」不存在。
# 旧代码（v1.3.0 及以前）把 MODE_FAN=2 / MODE_DRY=8 记反了 → 选「送风」真发出去是
# 除湿、选「除湿」发出去是 8（无效码，设备不动）。
MODE_COOL = 1
MODE_DRY = 2           # 除湿（含净化）
MODE_FAN = 3           # 送风
MODE_HEAT = 4
MODE_FLOOR_HEAT = 16   # 地暖（上报 3 + 位）
MODE_DRY_FLOOR_HEAT = 17   # 除湿+地暖（上报 2 + 位）
MODE_HEAT_FLOOR_HEAT = 18  # 制热+地暖（上报 4 + 位）

REPORT_MODE_COOL = 1
REPORT_MODE_DRY = 2
REPORT_MODE_FAN_OR_FLOOR = 3   # 送风 或 地暖，看 Bit0/Bit1
REPORT_MODE_HEAT = 4

# 上报码 → HA hvac_mode（不含地暖判断；地暖由 floor_heat 属性单独覆盖）
MODE_TO_HVAC: dict[int, str] = {
    REPORT_MODE_COOL: "cool",
    REPORT_MODE_DRY: "dry",
    REPORT_MODE_FAN_OR_FLOOR: "fan_only",
    REPORT_MODE_HEAT: "heat",
}
# HA hvac_mode → 下发码（不含地暖；叠加地暖走 hvac_to_set_mode）
HVAC_TO_MODE: dict[str, int] = {
    "cool": MODE_COOL,
    "dry": MODE_DRY,
    "heat": MODE_HEAT,
    "fan_only": MODE_FAN,
}

# 无地暖时：上报码 → 下发码
_PLAIN_SET_MODES: dict[int, int] = {
    REPORT_MODE_COOL: MODE_COOL,
    REPORT_MODE_DRY: MODE_DRY,
    REPORT_MODE_FAN_OR_FLOOR: MODE_FAN,
    REPORT_MODE_HEAT: MODE_HEAT,
}
# 有地暖时：上报码 → 下发码（叠加组合）
_FLOOR_SET_MODES: dict[int, int] = {
    REPORT_MODE_DRY: MODE_DRY_FLOOR_HEAT,
    REPORT_MODE_FAN_OR_FLOOR: MODE_FLOOR_HEAT,
    REPORT_MODE_HEAT: MODE_HEAT_FLOOR_HEAT,
}


def report_to_set_mode(report_mode: int, floor_heat: bool) -> int:
    """上报状态 → 保持「当前状态」所需的下发码（改温度/风量/开关机时用）。

    地暖开着时必须把叠加组合翻出来：上报 4+位 → 18（不是 4，4 会退掉地暖）。
    """
    if floor_heat:
        return _FLOOR_SET_MODES.get(report_mode, MODE_FLOOR_HEAT)
    return _PLAIN_SET_MODES.get(report_mode, MODE_COOL)


def hvac_to_set_mode(hvac_mode: str, floor_heat: bool) -> int:
    """用户在 climate 上选模式时的下发码。

    地暖开着就保留地暖（制热→18、除湿→17、送风→16）；
    制冷一律退出地暖（不存在 制冷+地暖）。
    """
    base = HVAC_TO_MODE.get(hvac_mode, MODE_COOL)
    if floor_heat and base != MODE_COOL:
        return {
            MODE_HEAT: MODE_HEAT_FLOOR_HEAT,
            MODE_DRY: MODE_DRY_FLOOR_HEAT,
            MODE_FAN: MODE_FLOOR_HEAT,
        }.get(base, base)
    return base


def floor_on_set_mode(report_mode: int) -> int:
    """地暖开关 ON：在当前模式上叠加地暖（4→18、2→17、其余→16）。"""
    return {
        REPORT_MODE_HEAT: MODE_HEAT_FLOOR_HEAT,
        REPORT_MODE_DRY: MODE_DRY_FLOOR_HEAT,
    }.get(report_mode, MODE_FLOOR_HEAT)


def floor_off_set_mode(report_mode: int) -> int | None:
    """地暖开关 OFF：只退地暖、保留原模式；单独地暖（没别的模式可留）返回 None → 关机。"""
    return {
        REPORT_MODE_HEAT: MODE_HEAT,
        REPORT_MODE_DRY: MODE_DRY,
    }.get(report_mode)


def set_mode_to_report(set_mode: int) -> tuple[int, int, int]:
    """下发码 → 乐观回写用的 (上报 mode, Bit0, Bit1)。"""
    return {
        MODE_COOL: (REPORT_MODE_COOL, 0, 0),
        MODE_DRY: (REPORT_MODE_DRY, 0, 0),
        MODE_HEAT: (REPORT_MODE_HEAT, 0, 0),
        MODE_FAN: (REPORT_MODE_FAN_OR_FLOOR, 0, 0),
        MODE_FLOOR_HEAT: (REPORT_MODE_FAN_OR_FLOOR, 1, 1),
        MODE_DRY_FLOOR_HEAT: (REPORT_MODE_DRY, 1, 1),
        MODE_HEAT_FLOOR_HEAT: (REPORT_MODE_HEAT, 1, 1),
    }.get(set_mode, (REPORT_MODE_COOL, 0, 0))

# ---------------------------------------------------------------- 预设：地暖叠加组合
# HA 的 HVACMode 是固定枚举（off/cool/heat/dry/fan_only），塞不进
# 「地暖 / 地暖+制热 / 地暖+除湿」这三档，所以它们走 climate 的 preset_mode
# （HA 前端和第三方空调卡片都会把 preset_modes 渲染成一排按钮）。
# 每台内机的地暖开关（switch）保留不变，两条路下发的是同一组码。
PRESET_FLOOR = "地暖"
PRESET_HEAT_FLOOR = "地暖+制热"
PRESET_DRY_FLOOR = "地暖+除湿"

PRESET_MODES = [PRESET_FLOOR, PRESET_HEAT_FLOOR, PRESET_DRY_FLOOR]

# 选预设 → 下发码（都是带 Bit0/Bit1 的叠加码）
PRESET_TO_SET_MODE = {
    PRESET_FLOOR: MODE_FLOOR_HEAT,
    PRESET_HEAT_FLOOR: MODE_HEAT_FLOOR_HEAT,
    PRESET_DRY_FLOOR: MODE_DRY_FLOOR_HEAT,
}

# 上报码 → 当前预设（只在 iu42Bit0/Bit1 成对为 1 时才成立）
PRESET_FROM_REPORT_MODE = {
    REPORT_MODE_FAN_OR_FLOOR: PRESET_FLOOR,
    REPORT_MODE_HEAT: PRESET_HEAT_FLOOR,
    REPORT_MODE_DRY: PRESET_DRY_FLOOR,
}

# 风量编码
WIND_AUTO = 0
WIND_LOW = 1
WIND_MID = 2
WIND_HIGH = 3

WIND_TO_FAN: dict[int, str] = {
    WIND_AUTO: "auto",
    WIND_LOW: "low",
    WIND_MID: "medium",
    WIND_HIGH: "high",
}
FAN_TO_WIND: dict[str, int] = {
    "auto": WIND_AUTO,
    "low": WIND_LOW,
    "medium": WIND_MID,
    "high": WIND_HIGH,
}

# ---------------------------------------------------------------- 温度

TEMP_MIN = 16
TEMP_MAX = 32
TEMP_STEP = 1.0

# ---------------------------------------------------------------- 轮询

DEFAULT_SCAN_INTERVAL = 60          # 状态轮询（秒）
MIN_SCAN_INTERVAL = 15              # 下限：别把约克云打爆
MAX_SCAN_INTERVAL = 600             # 上限
ONLINE_SCAN_INTERVAL = 300          # 在线状态轮询（秒）
COMMAND_DELAY = 1.5                 # 控制后等待（秒），与集成一致
PENDING_GRACE = 30.0               # 下发后按下发值占位的宽限期（秒），等云端回读跟上
SCENE_REFRESH_INTERVAL = 3600       # 场景/定时慢刷新（秒）：列表接口一次请求，App 改动 1 小时内同步

# ---------------------------------------------------------------- 字段名（status）

F_ROUND_TIME = "roundTime"
F_IEZ_CODE = "iezCode"
F_IU_ID = "iuId"
F_IU_NO = "iuNo"
F_SYSTEM_NO = "systemNo"
F_IU_TYPE = "iuType"
F_ONOFF = "iu28Onoff"
F_MODE = "iu29Mode"
F_WIND = "iu30Wind"
F_SET_TEMP = "iu31Temp"
F_HUMI = "iu32Humi"
F_ALARM = "iu35Alarm"
F_T_OUT = "iu38To"
F_T_IN = "iu39Ti"
F_TWI = "iu44Twi"
F_TWO = "iu44Two"

# ---------------------------------------------------------------- 配置键

CONF_PHONE = "phone"
CONF_PASSWORD = "password"
CONF_SCAN_INTERVAL = "scan_interval"

# ---------------------------------------------------------------- 错误码

ERROR_AUTH_FAILED = "invalid_auth"
ERROR_CANNOT_CONNECT = "cannot_connect"
ERROR_UNKNOWN = "unknown"
