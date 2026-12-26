interface SectionHeadingProps {
  label: string;
  title: string;
  description: string;
}

export function SectionHeading({
  label,
  title,
  description,
}: SectionHeadingProps) {
  return (
    <div className="max-w-[36rem]">
      <p className="text-[13px] font-medium text-[#fb923c]">{label}</p>
      <h2 className="mt-2 text-[28px] font-medium leading-[1.15] tracking-[-0.015em] text-[#eef0f5] sm:text-[32px]">
        {title}
      </h2>
      <p className="mt-3 text-[15px] leading-[1.6] text-[#a3a9b8]">
        {description}
      </p>
    </div>
  );
}
