import {
  ArrowRight,
  BookOpen,
  ChatCircle,
  FileText,
  UploadSimple,
  Plus,
  Check,
  X,
  MagnifyingGlass,
  Clock,
  ShieldCheck,
  DownloadSimple,
  Sparkle,
  Trash,
  Info,
  Link,
} from "@phosphor-icons/react";
const icons = {
  arrow: ArrowRight,
  book: BookOpen,
  chat: ChatCircle,
  file: FileText,
  upload: UploadSimple,
  plus: Plus,
  check: Check,
  close: X,
  search: MagnifyingGlass,
  clock: Clock,
  shield: ShieldCheck,
  download: DownloadSimple,
  sparkle: Sparkle,
  trash: Trash,
  info: Info,
  link: Link,
};
export default function Icon({
  name,
  size = 18,
}: {
  name: string;
  size?: number;
}) {
  const Glyph = icons[name as keyof typeof icons] ?? FileText;
  return <Glyph size={size} weight="regular" aria-hidden="true" />;
}
