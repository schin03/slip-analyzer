import { usePicks } from '../hooks/usePicks'
import type { Pick } from '../lib/api'

const percent = (p: number) => `${Math.round(p * 100)}%`
const label = (pick: Pick) =>
    `${pick.player} ${pick.side} ${pick.line} ${pick.stat === 'pra' ? 'PRA' : pick.stat}`

export default function Picks() {
    const state = usePicks()

    if (state.status === 'loading') return <p className="mt-4 text-zinc-400">Loading picks…</p>
    if (state.status === 'error') {
        return <p className="mt-4 text-red-400">Could not load picks: {state.message}</p>
    }

    const { picks, parlays, generated_at } = state.data
    if (!picks.length || !generated_at) {
        return <p className="mt-4 text-zinc-400">No picks for games still to start today.</p>
    }

    return (
        <>
            <h2 className="mt-4 text-xl font-semibold">Top Picks</h2>
            <p className="mt-2 text-sm text-zinc-400">
                Generated {new Date(generated_at).toLocaleString()}. Injuries and late scratches are
                not known: check each player is playing. Lines are estimates, so compare with Bet365
                and take a price only if it is at least the minimum odds.
            </p>
            <ul className="mt-4 divide-y divide-zinc-800">
                {picks.map((pick) => (
                    <li key={pick.player_id} className="py-3">
                        <p className="font-medium">{label(pick)}</p>
                        <p className="text-sm text-zinc-300">
                            {pick.game} · {percent(pick.probability)} · minimum odds{' '}
                            {pick.min_odds.toFixed(2)}
                        </p>
                        <p className="text-sm text-zinc-500">
                            {pick.nearby
                                .map((n) => `At ${n.line}: ${n.min_odds.toFixed(2)}`)
                                .join(' · ')}
                        </p>
                    </li>
                ))}
            </ul>
            {parlays.length > 0 && (
                <>
                    <h2 className="mt-8 text-xl font-semibold">2-leg parlays</h2>
                    <ul className="mt-4 divide-y divide-zinc-800">
                        {parlays.map((parlay) => (
                            <li key={parlay.legs[0].player_id} className="py-3">
                                <p className="font-medium">{parlay.legs.map(label).join(' + ')}</p>
                                <p className="text-sm text-zinc-300">
                                    {percent(parlay.probability)} · minimum odds{' '}
                                    {parlay.min_odds.toFixed(2)}
                                </p>
                            </li>
                        ))}
                    </ul>
                </>
            )}
        </>
    )
}
