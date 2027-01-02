import Footer from './components/Footer'
import Header from './components/Header'
import BackendStatus from './components/BackendStatus'
import Picks from './components/Picks'

export default function App() {
    return (
        <div className="flex min-h-screen flex-col">
            <Header />
            <main className="mx-auto w-full max-w-6xl flex-1 px-6 py-10">
                <BackendStatus/>
                <Picks />
            </main>
            <Footer />
        </div>
    )
}