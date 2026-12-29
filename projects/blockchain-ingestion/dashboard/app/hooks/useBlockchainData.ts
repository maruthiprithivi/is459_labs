'use client'

import useSWR from 'swr'
import type { MetricsData } from '@/app/lib/types'
import { fetchJson } from '@/app/lib/utils'

export function useBlockchainData() {
  const { data, error, mutate, isLoading } = useSWR<MetricsData>(
    '/api/data',
    fetchJson,
    {
      refreshInterval: 5000, // Refresh every 5 seconds
      revalidateOnFocus: true,
      revalidateOnReconnect: true,
      dedupingInterval: 2000,
    }
  )

  return {
    data,
    isLoading,
    isError: error,
    mutate,
  }
}
