import { describe, expect, it } from 'vitest'

import {
  formatBytes,
  formatCurrency,
  formatDuration,
  formatInteger,
  formatPercent,
  formatTokens,
  shortenPath,
} from './format'

describe('formatTokens', () => {
  it('mantem numeros pequenos legiveis', () => {
    expect(formatTokens(0)).toBe('0')
    expect(formatTokens(999)).toBe('999')
  })

  it('abrevia milhares e milhoes', () => {
    expect(formatTokens(1_500)).toBe('1.5k')
    expect(formatTokens(268_000)).toBe('268.0k')
    expect(formatTokens(2_450_000)).toBe('2.45M')
    expect(formatTokens(3_100_000_000)).toBe('3.10B')
  })

  it('nao quebra com valores invalidos', () => {
    expect(formatTokens(Number.NaN)).toBe('0')
  })
})

describe('formatCurrency', () => {
  it('formata em dolar com duas casas', () => {
    expect(formatCurrency(23.5)).toBe('$23.50')
    expect(formatCurrency(0)).toBe('$0.00')
  })

  it('aceita mais casas para valores pequenos', () => {
    expect(formatCurrency(0.0123, 4)).toBe('$0.0123')
  })
})

describe('formatDuration', () => {
  it('usa horas quando passa de 60 minutos', () => {
    expect(formatDuration(3_600)).toBe('1h 0min')
    expect(formatDuration(5_400)).toBe('1h 30min')
  })

  it('usa minutos e segundos', () => {
    expect(formatDuration(90)).toBe('1min 30s')
    expect(formatDuration(45)).toBe('45s')
  })

  it('devolve travessao para duracao invalida', () => {
    expect(formatDuration(0)).toBe('—')
    expect(formatDuration(-5)).toBe('—')
  })
})

describe('formatPercent', () => {
  it('inclui o sinal e uma casa decimal', () => {
    expect(formatPercent(28.14)).toBe('28.1%')
    expect(formatPercent(100)).toBe('100.0%')
  })
})

describe('formatInteger', () => {
  it('arredonda e agrupa milhares', () => {
    expect(formatInteger(1234.6)).toBe('1.235')
  })
})

describe('shortenPath', () => {
  it('mantem caminhos curtos intactos', () => {
    expect(shortenPath('/home/ubuntu')).toBe('/home/ubuntu')
  })

  it('encurta caminhos longos pelo fim', () => {
    expect(shortenPath('/home/ubuntu/myfiles/app', 2)).toBe('.../myfiles/app')
  })
})

describe('formatBytes', () => {
  it('usa bytes sem decimal', () => {
    expect(formatBytes(0)).toBe('0 B')
    expect(formatBytes(512)).toBe('512 B')
  })

  it('escala para kB, MB e GB', () => {
    expect(formatBytes(1024)).toBe('1.00 kB')
    expect(formatBytes(733_334)).toBe('716.1 kB')
    expect(formatBytes(5 * 1024 * 1024)).toBe('5.00 MB')
    expect(formatBytes(3 * 1024 * 1024 * 1024)).toBe('3.00 GB')
  })

  it('trata valores invalidos', () => {
    expect(formatBytes(Number.NaN)).toBe('0 B')
    expect(formatBytes(-10)).toBe('0 B')
  })
})
