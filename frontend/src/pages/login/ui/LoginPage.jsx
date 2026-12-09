import { useState } from 'react'
import { Bot, CheckCircle2, ShieldCheck, ArrowUpRight } from 'lucide-react'

export function LoginPage({
  onLogin
}) {
  const [name, setName] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  return <div className="login-screen">
      <div className="login-decoration">
        <div className="login-orbit orbit-one" />
        <div className="login-orbit orbit-two" />
        <div className="login-art">
          <Bot size={88} />
          <span className="art-pulse" />
        </div>
        <div className="login-copy">
          <span className="eyebrow light">ROBOT MANAGEMENT SYSTEM</span>
          <h1>Управляйте роботами.<br /><em>Не усложняйте процессы.</em></h1>
          <p>Единое рабочее пространство для сервисных роботов, задач и инфраструктуры предприятия.</p>
          <div className="login-proof">
            <span><CheckCircle2 size={16} /> Единый мониторинг</span>
            <span><CheckCircle2 size={16} /> Контроль задач</span>
          </div>
        </div>
      </div>
      <div className="login-form-wrap">
        <div className="login-form">
          <div className="brand login-brand">
            <div className="brand-mark">
              <Bot size={22} />
            </div>
            <div>
              <b>rms<span>.</span></b>
              <small>ROBOT MANAGEMENT</small>
            </div>
          </div>
          <div className="form-heading">
            <h2>Добро пожаловать</h2>
            <p>Войдите в систему</p>
          </div>
          <form onSubmit={async e => {
          e.preventDefault();
          if (busy || !name.trim()) return
          setBusy(true)
          setError('')
          try { await onLogin(name.trim(), password) }
          catch (err) { setError(err instanceof TypeError ? 'Сервер недоступен' : err.message) }
          finally { setBusy(false) }
        }}>
            <label>Логин<input value={name} onChange={e => setName(e.target.value)} placeholder="Введите логин" required /></label>
            <label>Пароль<input type="password" value={password} onChange={e => setPassword(e.target.value)} placeholder="Введите пароль" required /></label>
            {error && <p role="alert">{error}</p>}
            <button disabled={busy} className="primary-button full-width" type="submit">Войти в систему <ArrowUpRight size={17} /></button>
          </form>
          <div className="demo-note">
            <ShieldCheck size={16} />
            <span>Используйте учётную запись RMS.</span>
          </div>
        </div>
      </div>
    </div>;
}
