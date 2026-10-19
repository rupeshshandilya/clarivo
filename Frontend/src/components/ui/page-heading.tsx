type PageHeadingProps = {
  eyebrow: string;
  title: string;
  description: string;
  action?: React.ReactNode;
};

export function PageHeading({ eyebrow, title, description, action }: PageHeadingProps) {
  return (
    <header className="flex flex-col gap-5 sm:flex-row sm:items-end sm:justify-between">
      <div className="max-w-3xl">
        <p className="text-xs font-semibold uppercase tracking-[0.16em] text-[#335cff]">{eyebrow}</p>
        <h1 className="mt-2 text-3xl font-bold tracking-[-0.035em] text-[#172033] sm:text-4xl">{title}</h1>
        <p className="mt-3 text-sm leading-6 text-[#68748a] sm:text-base">{description}</p>
      </div>
      {action}
    </header>
  );
}
