import Link from 'next/link';

export default function HomePage() {
  return (
    <div className="flex flex-col justify-center text-center flex-1 max-w-3xl mx-auto px-6">
      <p className="mb-3 text-sm font-medium text-fd-muted-foreground">YAML to shell to DAG execution</p>
      <h1 className="text-4xl font-semibold mb-4">annopi workflow documentation</h1>
      <p className="text-fd-muted-foreground mb-8">
        A focused guide for reviewing annopi internals and running the bulk RNA-seq
        HISAT2 to matrix example.
      </p>
      <div>
        <Link href="/docs" className="font-medium underline underline-offset-4">
          Open docs
        </Link>
      </div>
    </div>
  );
}
