import { Comparison } from "@/components/scenario-comparison";

export default async function ComparePage({
  searchParams,
}: {
  searchParams: Promise<{ open?: string; closed?: string }>;
}) {
  const { open, closed } = await searchParams;
  return <Comparison key={JSON.stringify([open, closed])} open={open ?? ""} closed={closed ?? ""} />;
}
