import Loader from "./Loader.jsx";

export default function Wait({ error, load }) {
  if (!error) return <Loader>Loading</Loader>;
  return <div role="alert"><p className="mb-3 font-bold">{error}</p><button className="btn" onClick={load}>Try again</button></div>;
}
