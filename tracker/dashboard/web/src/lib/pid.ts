/**
 * 自定义题(面试原题、别的平台的题)的编号从 CUSTOM_BASE 往上排, 和 LeetCode 题号不撞。
 * 后端、复习、打卡全都还是按整数编号走; 只有显示给人看的时候换成 C1, C2 …
 * 和 dashboard/fetch_desc.py 的 CUSTOM_BASE 保持一致。
 */
export const CUSTOM_BASE = 100000

export function isCustom(id: number): boolean {
  return id > CUSTOM_BASE
}

/** 100001 -> "C1", 105 -> "105" */
export function pidLabel(id: number | string): string {
  const n = Number(id)
  return Number.isInteger(n) && isCustom(n) ? `C${n - CUSTOM_BASE}` : String(id)
}

/** 输入框里的 "105" / "#105" / "C1" / "c1" -> 编号; 认不出来返回 null */
export function parsePid(s: string): number | null {
  const t = s.trim().replace(/^#/, '')
  let m = /^\d+$/.exec(t)
  if (m) return Number(t)
  m = /^c(\d+)$/i.exec(t)
  return m && Number(m[1]) > 0 ? CUSTOM_BASE + Number(m[1]) : null
}
