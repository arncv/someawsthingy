import { useEffect, useId, useState } from 'react'
import type { FormEvent } from 'react'
import { createRoot } from 'react-dom/client'
import type { Comparison, Result, Study } from './types'
import './style.css'

const labels = {
  allow: 'Allowed',
  explicit_deny: 'Explicit deny',
  implicit_deny: 'Implicit deny',
  unsupported: 'Unsupported',
}
const explanations: Record<string, string> = {
  matching_deny: 'A matching explicit deny takes precedence over every allow.',
  direct_user_grant: 'The bucket policy grants access directly to this same-account IAM user.',
  missing_grant: 'No identity or direct bucket grant covers this request.',
  identity_grant: 'A matching identity statement grants access.',
  identity_and_boundary: 'The identity policy grants access and the boundary permits it.',
  missing_boundary_allow: 'The identity policy grants access, but the boundary has no matching allow.',
  outside_model: 'The request or policy uses semantics outside the IAMScope model.',
}

function Trace({ title, result, policy }: { title: string; result: Result; policy: unknown }) {
  const [selected, setSelected] = useState<string>()
  const evidence = result.matches.find((match) => match.ref === selected)
  const resourceEdges = result.graph.edges.filter((edge) => edge.target === 'resource')
  const principal = result.graph.nodes.find((node) => node.id === 'principal')
  const resource = result.graph.nodes.find((node) => node.id === 'resource')

  return <article className="panel">
    <h3>{title}</h3>
    <p className={`decision ${result.decision}`}>{labels[result.decision]}</p>
    <p>{explanations[result.rule]}</p>
    {result.issues.length > 0 && <ul>{result.issues.map((issue) => <li key={issue}>{issue}</li>)}</ul>}
    <div className="graph" aria-label={`${title} permission relationships`}>
      <div className="node"><span>Principal</span><code>{principal?.label}</code></div>
      <ul className="edges">
        {resourceEdges.map((edge) => <li key={edge.evidence}>
          <button type="button" aria-pressed={selected === edge.evidence} onClick={() => setSelected(edge.evidence)}>
            <span aria-hidden="true">↓ </span>
            {result.graph.nodes.find((node) => node.id === edge.source)?.label} · {edge.label}
          </button>
        </li>)}
        {!resourceEdges.length && <li>No matching policy relationships</li>}
      </ul>
      <div className="node"><span>Resource</span><code>{resource?.label}</code></div>
    </div>
    {evidence && <div className="evidence"><strong>{evidence.ref}</strong><pre>{JSON.stringify(evidence.statement, null, 2)}</pre></div>}
    {policy !== undefined && <details><summary>View policy documents</summary><pre>{JSON.stringify(policy, null, 2)}</pre></details>}
  </article>
}

function Compare({ result, policies }: { result: Comparison; policies: Study['input'] }) {
  const [index, setIndex] = useState(0)
  const headingId = useId()
  const requestId = useId()
  const row = result.requests[index] ?? result.requests[0]
  return <section aria-labelledby={headingId}>
    <h2 id={headingId}>Compare decisions</h2>
    <div className="request">
      <label htmlFor={requestId}>Request</label>
      <select id={requestId} value={index} onChange={(event) => setIndex(Number(event.target.value))}>
        {result.requests.map(({ request }, i) =>
          <option key={i} value={i}>{request.id} · {request.action} · {request.resource.split(':::').at(-1)}</option>)}
      </select>
    </div>
    <div className="comparison" key={index}>
      <Trace title="Before remediation" result={row.before} policy={policies.before} />
      <Trace title="After remediation" result={row.after} policy={policies.after} />
    </div>
  </section>
}

function Workbench({ study }: { study: Study }) {
  const [input, setInput] = useState(JSON.stringify(study.input, null, 2))
  const [run, setRun] = useState<{ result: Comparison; policies: Study['input'] }>()
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setBusy(true)
    setRun(undefined)
    setError('')
    try {
      const payload = JSON.parse(input)
      const response = await fetch('/api/compare', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      })
      if (response.status === 422) {
        const body = await response.json()
        throw new Error(body.detail.map((item: { loc: string[]; msg: string }) =>
          `${item.loc.join('.')}: ${item.msg}`).join('\n'))
      }
      if (!response.ok) throw new Error('Start the FastAPI workbench on port 8010 and retry.')
      setRun({ result: await response.json(), policies: payload })
    } catch (failure) {
      setError(String(failure))
    } finally {
      setBusy(false)
    }
  }

  return <section className="study">
    <h2>Scenario workbench</h2>
    <form onSubmit={submit}>
      <label htmlFor="scenario">Synthetic scenario JSON</label>
      <textarea id="scenario" value={input} onChange={(event) => setInput(event.target.value)} spellCheck={false} rows={16} />
      <button disabled={busy}>{busy ? 'Evaluating…' : 'Run comparison'}</button>
    </form>
    {error && <p role="alert" className="error">{error}</p>}
    {run && <Compare {...run} />}
  </section>
}

const headings: Record<string, string> = {
  mechanism: 'How it works', weakness: 'Where the risk comes from',
  demonstration: 'Synthetic demonstration', evidence: 'Evidence',
  remediation: 'Remediation', validation: 'How to verify the fix', limitations: 'Limitations',
}

function App() {
  const [cases, setCases] = useState<Study[]>()
  const [error, setError] = useState('')
  const [hash, setHash] = useState(window.location.hash.slice(1))
  useEffect(() => {
    function update() { setHash(window.location.hash.slice(1)) }
    window.addEventListener('hashchange', update)
    return () => window.removeEventListener('hashchange', update)
  }, [])
  useEffect(() => {
    fetch(`${import.meta.env.BASE_URL}cases.json`)
      .then((response) => {
        if (!response.ok) throw new Error('Cannot load case studies.')
        return response.json()
      })
      .then((catalog) => {
        if (catalog.schema_version !== 1 || !catalog.cases.length) throw new Error('Invalid case catalog.')
        setCases(catalog.cases)
      })
      .catch(() => setError('Case studies could not load. Generate the case catalog and reload.'))
  }, [])
  const study = cases?.find((item) => item.id === hash) ?? cases?.[0]

  return <>
    <header className="masthead"><div><strong>SecurityAtlas</strong><span>AWS IAM research</span></div></header>
    <main>
      <div className="intro">
        <h1>IAMScope</h1>
        <p>Trace AWS IAM decisions from request to policy statement. Compare synthetic scenarios before and after remediation.</p>
      </div>
      {error && <p role="alert">{error}</p>}
      {!study && !error && <p role="status">Loading case studies…</p>}
      {study && <div className="layout">
        <nav aria-label="Case studies">
          <h2>Case studies</h2>
          {cases?.map((item) => <a key={item.id} href={`#${item.id}`} aria-current={study.id === item.id ? 'page' : undefined}>{item.title}</a>)}
        </nav>
        <div key={study.id} className="content">
          <h2 className="case-title">{study.title}</h2>
          <p className="provenance">Synthetic fixture · Validated against the IAMScope model</p>
          <Compare result={study.result} policies={study.input} />
          <section className="study">
            <h2>Research notes</h2>
            <dl>{Object.entries(headings).map(([field, label]) => <div key={field}>
              <dt>{label}</dt><dd>{study.study[field]}</dd>
            </div>)}</dl>
            <p>Fixture authorship and license · {study.provenance.author} · {study.provenance.license}</p>
            <a href={study.provenance.source}>AWS documentation for this case</a>
          </section>
          {import.meta.env.DEV && <Workbench study={study} />}
        </div>
      </div>}
    </main>
  </>
}

createRoot(document.getElementById('root')!).render(<App />)
