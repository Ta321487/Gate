/** 场次三档票价。空档回落到「价格」。分排与 SeatStore.bandOf 一致。 */

function pickTier(raw, base) {
  const n = Number(raw)
  return Number.isFinite(n) && n > 0 ? n : base
}

export function seatTierView(row) {
  const baseRaw = Number(row?.author)
  const base = Number.isFinite(baseRaw) ? baseRaw : 0
  const front = pickTier(row?.priceFront ?? row?.price_front, base)
  const mid = pickTier(row?.priceMid ?? row?.price_mid, base)
  const back = pickTier(row?.priceBack ?? row?.price_back, base)
  const rows = Number(row?.seatRows ?? row?.seat_rows) || 0
  const used = rows <= 1 ? [front] : rows === 2 ? [front, back] : [front, mid, back]
  const min = Math.min(...used)
  const max = Math.max(...used)
  return { front, mid, back, min, spread: max - min > 0.009 }
}
