import { useEffect, useState } from 'react'
import { fetchPicks, type PicksResponse } from '../lib/api'

type PicksState =
    | { status: 'loading' }
    | { status: 'ready'; data: PicksResponse }
    | { status: 'error'; message: string }

export function usePicks(): PicksState {
    const [state, setState] = useState<PicksState>({ status: 'loading' })

    useEffect(() => {
        const controller = new AbortController()

        fetchPicks(controller.signal)
            .then((data) => setState({ status: 'ready', data }))
            .catch((err: unknown) => {
                if (err instanceof DOMException && err.name === 'AbortError') return
                const message = err instanceof Error ? err.message : 'Unknown error'
                setState({ status: 'error', message })
            })

        return () => controller.abort()
    }, [])

    return state
}
