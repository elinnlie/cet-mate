interface Props {
  title: string
  description: string
  features: string[]
}

function PlaceholderPage({ title, description, features }: Props) {
  return (
    <div className="page-body">
      <header className="page-head">
        <h1>{title}</h1>
        <p>{description}</p>
      </header>
      <div className="placeholder-card">
        <div className="placeholder-mark">即将上线</div>
        <ul>
          {features.map((feature) => (
            <li key={feature}>{feature}</li>
          ))}
        </ul>
      </div>
    </div>
  )
}

export default PlaceholderPage
