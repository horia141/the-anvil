/** The top of a page: what it is about, before anything else. */
export function Hero(props: { title: string; lead: string }) {
  return (
    <section className="wrap hero">
      <h1>{props.title}</h1>
      <p className="lead">{props.lead}</p>
    </section>
  );
}
