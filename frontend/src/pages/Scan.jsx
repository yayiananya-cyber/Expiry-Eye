import { useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Camera, Upload, ScanLine, AlertTriangle, Info, Loader2, RefreshCw } from 'lucide-react'
import { api } from '../services/api'
import { useInventory } from '../services/InventoryContext'
import { useToast } from '../components/Toast'
import FoodForm, { emptyFood } from '../components/FoodForm'
import { DATE_TYPE_LABEL, formatDate } from '../services/constants'

const MAX_MB = 8
const OK_TYPES = ['image/png', 'image/jpeg', 'image/webp', 'image/bmp']

export default function Scan() {
  const { add } = useInventory()
  const toast = useToast()
  const nav = useNavigate()
  const inputRef = useRef(null)
  const [file, setFile] = useState(null)
  const [preview, setPreview] = useState('')
  const [scanning, setScanning] = useState(false)
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')
  const [values, setValues] = useState(emptyFood())
  const [saving, setSaving] = useState(false)
  const [fieldErrors, setFieldErrors] = useState({})

  useEffect(() => () => preview && URL.revokeObjectURL(preview), [preview])

  const choose = (f) => {
    setError(''); setResult(null)
    if (!f) return
    if (!OK_TYPES.includes(f.type)) return setError('Unsupported file. Choose a PNG, JPG, WEBP or BMP image.')
    if (f.size > MAX_MB * 1024 * 1024) return setError(`That image is larger than ${MAX_MB} MB. Choose a smaller one.`)
    setFile(f); setPreview(URL.createObjectURL(f))
  }

  const scan = async () => {
    setScanning(true); setError(''); setResult(null)
    try {
      const r = await api.scan(file)
      setResult(r)
      // Pre-fill only what OCR actually found. Nothing is saved yet.
      setValues({
        ...emptyFood(),
        name: r.product_name || '',
        category: r.category || 'Other',
        labelled_date: r.suggested?.date || '',
        date_type: r.suggested?.date_type || 'other',
      })
    } catch (e) { setError(e.message) } finally { setScanning(false) }
  }

  const confirm = async (data) => {
    setSaving(true); setFieldErrors({})
    try {
      await add({ ...data, source: 'ocr_confirmed' })
      toast(`${data.name} added to your pantry`)
      nav('/pantry')
    } catch (e) { setFieldErrors(e.fields || {}); toast(e.message, 'error') } finally { setSaving(false) }
  }

  const reset = () => { setFile(null); setPreview(''); setResult(null); setError(''); setFieldErrors({}); if (inputRef.current) inputRef.current.value = '' }

  const pick = (c, date = c.date) => setValues((v) => ({ ...v, labelled_date: date, date_type: c.role === 'manufacture' ? v.date_type : c.date_type }))

  return (
    <>
      <div className="page-head">
        <div><h1>Smart Scan</h1><p className="muted">Photograph a food label. We read it with OCR, then you check every detail before anything is saved.</p></div>
      </div>

      <div className="scan-grid">
        <section className="card">
          <h2>1. Choose a label photo</h2>
          {preview ? (
            <img className="preview" src={preview} alt="Selected food label" />
          ) : (
            <button className="dropzone" onClick={() => inputRef.current?.click()}>
              <Camera size={30} /><strong>Take or upload a photo</strong>
              <span className="muted small">PNG, JPG, WEBP or BMP · up to {MAX_MB} MB. Use good light and keep the date in focus.</span>
            </button>
          )}
          <input ref={inputRef} type="file" accept="image/png,image/jpeg,image/webp,image/bmp" capture="environment" hidden
            onChange={(e) => choose(e.target.files?.[0])} />
          <div className="row">
            {preview && <button className="btn btn-ghost" onClick={reset}><RefreshCw size={16} /> Choose another</button>}
            {file && <button className="btn btn-primary" onClick={scan} disabled={scanning}>
              {scanning ? <><Loader2 size={18} className="spin" /> Reading label…</> : <><ScanLine size={18} /> Scan label</>}
            </button>}
            {!file && <button className="btn btn-soft" onClick={() => inputRef.current?.click()}><Upload size={17} /> Browse files</button>}
          </div>
          <p className="small muted">The image is read on the server and not stored.</p>
          {error && <div className="callout callout-error" role="alert"><AlertTriangle size={18} /> {error}</div>}
        </section>

        <section className="card">
          <h2>2. Review and confirm</h2>
          {!result && <p className="muted">Scan a label to see suggested details here. You can edit everything before saving.</p>}
          {result && (
            <>
              <div className="callout callout-info">
                <Info size={18} />
                <span>These are suggestions from OCR (read confidence {Math.round(result.ocr_confidence)}%). OCR can misread printed text, so compare each field with the package.</span>
              </div>
              {result.warnings.map((w) => <div key={w} className="callout callout-warn"><AlertTriangle size={18} /> {w}</div>)}

              {result.candidates.length > 0 && (
                <div className="candidates">
                  <h3>Dates found</h3>
                  <ul>
                    {result.candidates.map((c) => (
                      <li key={c.date + c.role}>
                        <button type="button" className={`chip ${values.labelled_date === c.date ? 'chip-on' : ''}`} onClick={() => pick(c)}>
                          <strong>{formatDate(c.date)}</strong>
                          <span>
                            {c.keyword ? `after "${c.keyword}"` : 'no keyword nearby'} · {c.role === 'manufacture' ? 'manufacture date, not a deadline' :
                              c.role === 'expiry' ? DATE_TYPE_LABEL[c.date_type] : 'unlabelled'}
                          </span>
                        </button>
                        {c.ambiguous && c.alternative_date && (
                          <button type="button" className={`chip chip-alt ${values.labelled_date === c.alternative_date ? 'chip-on' : ''}`} onClick={() => pick(c, c.alternative_date)}>
                            Or read as {formatDate(c.alternative_date)}
                          </button>
                        )}
                        {c.notes.map((n) => <p key={n} className="small muted">{n}</p>)}
                      </li>
                    ))}
                  </ul>
                </div>
              )}

              <FoodForm values={values} onChange={setValues} onSubmit={confirm} busy={saving} errors={fieldErrors}
                submitLabel="Confirm and add to pantry" />
              <details className="raw">
                <summary>Show raw OCR text</summary>
                <pre>{result.text || '(nothing readable)'}</pre>
                <p className="small muted">Engine: Tesseract {result.tesseract_version} · preprocessing: {result.ocr_variant}</p>
              </details>
            </>
          )}
        </section>
      </div>
    </>
  )
}
