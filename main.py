import json
import os
import random
from pathlib import Path

from astrbot.api import AstrBotConfig, logger
from astrbot.api.event import filter, AstrMessageEvent
from astrbot.api.star import Context, Star, register

# ============ 卡池数据 ============
POOLS = {
    "genshin": {
        "name": "原神",
        "five_star": ["刻晴", "莫娜", "七七", "琴", "迪卢克", "提纳里", "迪希雅"],
        "four_star": ["行秋", "香菱", "班尼特", "菲谢尔", "重云", "凝光", "北斗", "砂糖", "诺艾尔", "云堇"],
        "three_star": ["飞天御剑", "沐浴龙血的剑", "弹弓", "翡玉法球", "黑缨枪", "魔导绪论", "黎明神剑"],
    },
    "hsr": {
        "name": "崩坏星穹铁道",
        "five_star": ["布洛妮娅", "杰帕德", "克拉拉", "白露", "彦卿", "瓦尔特", "姬子"],
        "four_star": ["三月七", "丹恒", "黑塔", "希露瓦", "虎克", "娜塔莎", "素裳", "青雀", "阿兰", "艾丝妲"],
        "three_star": ["锋镝", "琥珀", "嘉果", "物穰", "黍", "灵钥", "轮契"],
    },
}

# ============ 配置项（在 WebUI 插件设置里调控） ============
CONFIG_SCHEMA = {
    "default_pool": {
        "type": "string",
        "default": "genshin",
        "description": "默认卡池：genshin(原神) 或 hsr(崩铁)",
    },
    "rate5": {
        "type": "float",
        "default": 0.006,
        "description": "五星基础概率（0.006 = 0.6%）",
    },
    "rate4": {
        "type": "float",
        "default": 0.051,
        "description": "四星基础概率（0.051 = 5.1%）",
    },
    "pity5": {
        "type": "int",
        "default": 90,
        "description": "五星保底抽数",
    },
    "pity4": {
        "type": "int",
        "default": 10,
        "description": "四星保底抽数",
    },
}


@register("astrbot_plugin_gacha", "流萤", "模拟原神/崩铁抽卡，概率后台可调", "1.0.0", config_schema=CONFIG_SCHEMA)
class GachaPlugin(Star):
    def __init__(self, context: Context, config: AstrBotConfig):
        super().__init__(context)
        self.config = config
        # 保底计数持久化到 AstrBot/data 目录（遵循官方建议，防止插件更新被覆盖）
        self.data_file = self._resolve_data_file()

    def _resolve_data_file(self) -> Path:
        base = Path(__file__).resolve()
        for p in base.parents:
            if (p / "data" / "plugins").is_dir():
                return p / "data" / "gacha_pity.json"
        data_dir = Path(os.getcwd()) / "data"
        data_dir.mkdir(parents=True, exist_ok=True)
        return data_dir / "gacha_pity.json"

    # ---------- 保底数据读写 ----------
    def _load_pity(self) -> dict:
        try:
            if self.data_file.exists():
                return json.loads(self.data_file.read_text(encoding="utf-8"))
        except Exception as e:
            logger.error(f"读取保底数据失败: {e}")
        return {}

    def _save_pity(self, data: dict):
        try:
            self.data_file.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception as e:
            logger.error(f"保存保底数据失败: {e}")

    def _get_pity_state(self, group_id: str) -> dict:
        data = self._load_pity()
        state = data.setdefault(group_id, {"pool": self.config.get("default_pool", "genshin"), "five_pity": 0, "four_pity": 0})
        return state, data

    # ---------- 抽卡核心 ----------
    def _roll_one(self, pool_key: str, state: dict) -> tuple:
        pool = POOLS.get(pool_key)
        if not pool:
            return 0, "未知卡池"
        rate5 = float(self.config.get("rate5", 0.006))
        rate4 = float(self.config.get("rate4", 0.051))
        pity5 = int(self.config.get("pity5", 90))
        pity4 = int(self.config.get("pity4", 10))

        state["five_pity"] += 1
        state["four_pity"] += 1
        r = random.random()

        # 五星：基础概率 或 大保底
        if r < rate5 or state["five_pity"] >= pity5:
            state["five_pity"] = 0
            state["four_pity"] = 0
            return 5, random.choice(pool["five_star"])
        # 四星：基础概率 或 保底
        if r < rate5 + rate4 or state["four_pity"] >= pity4:
            state["four_pity"] = 0
            return 4, random.choice(pool["four_star"])
        return 3, random.choice(pool["three_star"])

    # ---------- 指令：单抽 ----------
    @filter.command("抽卡")
    async def gacha_once(self, event: AstrMessageEvent):
        await self._do_gacha(event, 1)

    # ---------- 指令：十连 ----------
    @filter.command("抽卡十连")
    async def gacha_ten(self, event: AstrMessageEvent):
        await self._do_gacha(event, 10)

    # ---------- 指令：切换卡池 ----------
    @filter.command("抽卡切换")
    async def switch_pool(self, event: AstrMessageEvent):
        '''抽卡切换 原神/星铁'''
        parts = event.message_str.split()
        arg = parts[1] if len(parts) > 1 else ""
        pool_key = None
        if arg in ("原神", "genshin"):
            pool_key = "genshin"
        elif arg in ("星铁", "崩铁", "崩坏星穹铁道", "hsr"):
            pool_key = "hsr"
        if not pool_key:
            yield event.plain_result("可用卡池：原神(genshin)、星铁(hsr)。用法：抽卡切换 原神")
            return
        group_id = event.get_group_id() or "private"
        state, data = self._get_pity_state(group_id)
        state["pool"] = pool_key
        self._save_pity(data)
        yield event.plain_result(f"已切换卡池为：{POOLS[pool_key]['name']}")

    # ---------- 指令：查看配置 ----------
    @filter.command("抽卡配置")
    async def show_config(self, event: AstrMessageEvent):
        yield event.plain_result(
            f"当前配置：\n"
            f"默认卡池：{self.config.get('default_pool')}\n"
            f"五星概率：{float(self.config.get('rate5', 0.006)) * 100:.1f}%\n"
            f"四星概率：{float(self.config.get('rate4', 0.051)) * 100:.1f}%\n"
            f"五星保底：{self.config.get('pity5')} 抽\n"
            f"四星保底：{self.config.get('pity4')} 抽\n"
            f"（后台修改后需重载插件生效）"
        )

    # ---------- 抽卡实现 ----------
    async def _do_gacha(self, event: AstrMessageEvent, count: int):
        group_id = event.get_group_id() or "private"
        state, data = self._get_pity_state(group_id)
        pool_key = state.get("pool", self.config.get("default_pool", "genshin"))
        pool = POOLS.get(pool_key)

        results = []
        for _ in range(count):
            rarity, name = self._roll_one(pool_key, state)
            results.append((rarity, name))

        self._save_pity(data)

        # 排序：3星 → 4星 → 5星（欧气最后揭晓）
        results.sort(key=lambda x: x[0])
        lines = []
        for rarity, name in results:
            lines.append(f"{'★' * rarity} {name}")
        if count == 10:
            five_count = sum(1 for r, _ in results if r == 5)
            lines.append(f"\n✨ 十连出货：{five_count} 个五星！" if five_count else "\n😢 本次十连没有五星，继续加油")

        pity5 = int(self.config.get("pity5", 90))
        yield event.plain_result(
            f"🎰 {pool['name']} · 抽卡 x{count}\n" + "\n".join(lines) +
            f"\n\n📊 距五星保底还剩 {max(0, pity5 - state['five_pity'])} 抽"
        )
