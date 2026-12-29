import useSWR from 'swr'
import { fetchJson } from '@/app/lib/utils'

export function useBitcoinBlocksPreview() {
  const { data, error, isLoading } = useSWR('/api/preview/bitcoin-blocks', fetchJson, {
    refreshInterval: 10000, // Refresh every 10 seconds
  })

  return {
    data,
    isLoading,
    isError: error,
  }
}

export function useBitcoinTransactionsPreview() {
  const { data, error, isLoading } = useSWR('/api/preview/bitcoin-transactions', fetchJson, {
    refreshInterval: 10000,
  })

  return {
    data,
    isLoading,
    isError: error,
  }
}

export function useSolanaBlocksPreview() {
  const { data, error, isLoading } = useSWR('/api/preview/solana-blocks', fetchJson, {
    refreshInterval: 10000,
  })

  return {
    data,
    isLoading,
    isError: error,
  }
}

export function useSolanaTransactionsPreview() {
  const { data, error, isLoading } = useSWR('/api/preview/solana-transactions', fetchJson, {
    refreshInterval: 10000,
  })

  return {
    data,
    isLoading,
    isError: error,
  }
}
