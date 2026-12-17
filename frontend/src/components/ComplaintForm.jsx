import { useState } from 'react'
import { LoaderCircle, Send, Sparkles } from 'lucide-react'

const presets = [
  {
    label: 'Marathi · water leak',
    text: 'पवई तलावाजवळ मुख्य पाण्याची पाइपलाइन फुटली आहे आणि स्वच्छ पाणी रस्त्यावर वाहत आहे.',
  },
  {
    label: 'Hindi · drain + road',
    text: 'नाली पूरी तरह जाम है और बारिश का पानी सड़क पर भर गया है। सड़क के गड्ढों से लोगों को आने-जाने में बहुत परेशानी हो रही है।',
  },
  {
    label: 'English · streetlight',
    text: 'The streetlight outside the community garden has been broken for a week, leaving the footpath completely dark at night.',
  },
]

function ComplaintForm({ wards, onSubmit }) {
  const [ward, setWard] = useState('')
  const [text, setText] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')

  const submitComplaint = async (event) => {
    event.preventDefault()
    setSubmitting(true)
    setError('')
    try {
      await onSubmit({ text, ward })
      setText('')
    } catch (requestError) {
      setError(requestError.message)
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-6">
      <div className="mb-5 flex items-start justify-between gap-3">
        <div>
          <p className="text-xs font-bold uppercase tracking-[0.16em] text-emerald-700">
            New report
          </p>
          <h2 className="mt-1 text-xl font-semibold text-slate-950">Route a complaint</h2>
          <p className="mt-1 text-sm text-slate-500">
            Write naturally in Marathi, Hindi, English, or Hinglish.
          </p>
        </div>
        <span className="rounded-xl bg-emerald-50 p-2.5 text-emerald-700">
          <Send size={18} />
        </span>
      </div>

      <form onSubmit={submitComplaint} className="space-y-4">
        <label className="block">
          <span className="mb-1.5 block text-xs font-semibold text-slate-600">Ward</span>
          <select
            required
            value={ward}
            onChange={(event) => setWard(event.target.value)}
            className="w-full rounded-lg border border-slate-200 bg-slate-50 px-3 py-2.5 text-sm text-slate-800 outline-none focus:border-emerald-500 focus:ring-2 focus:ring-emerald-100"
          >
            <option value="">Select a ward</option>
            {wards.map((item) => (
              <option key={item} value={item}>
                {item}
              </option>
            ))}
          </select>
        </label>

        <div>
          <div className="mb-2 flex items-center gap-1.5 text-xs font-semibold text-slate-600">
            <Sparkles size={13} className="text-amber-500" />
            Try a sample
          </div>
          <div className="flex flex-wrap gap-2">
            {presets.map((preset) => (
              <button
                key={preset.label}
                type="button"
                onClick={() => {
                  setText(preset.text)
                  setError('')
                }}
                className="rounded-full border border-slate-200 px-3 py-1.5 text-[11px] font-semibold text-slate-600 transition hover:border-emerald-300 hover:bg-emerald-50 hover:text-emerald-800"
              >
                {preset.label}
              </button>
            ))}
          </div>
        </div>

        <label className="block">
          <span className="mb-1.5 block text-xs font-semibold text-slate-600">
            Complaint details
          </span>
          <textarea
            required
            minLength={4}
            maxLength={2000}
            rows={5}
            value={text}
            onChange={(event) => setText(event.target.value)}
            placeholder="Describe the issue, location, and how it affects residents…"
            className="w-full resize-y rounded-lg border border-slate-200 bg-slate-50 px-3 py-3 text-sm leading-6 text-slate-800 outline-none placeholder:text-slate-400 focus:border-emerald-500 focus:ring-2 focus:ring-emerald-100"
          />
          <span className="mt-1 block text-right text-[11px] text-slate-400">
            {text.length}/2000
          </span>
        </label>

        {error && (
          <p role="alert" className="rounded-lg bg-rose-50 px-3 py-2 text-xs text-rose-700">
            Could not submit complaint: {error}
          </p>
        )}
        <button
          type="submit"
          disabled={submitting || !wards.length}
          className="inline-flex w-full items-center justify-center gap-2 rounded-lg bg-emerald-700 px-4 py-3 text-sm font-semibold text-white transition hover:bg-emerald-800 disabled:cursor-not-allowed disabled:opacity-60"
        >
          {submitting ? <LoaderCircle size={16} className="animate-spin" /> : <Send size={15} />}
          {submitting ? 'Routing complaint…' : 'Analyze & route'}
        </button>
      </form>
    </section>
  )
}

export default ComplaintForm
