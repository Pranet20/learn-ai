import { redirect } from "next/navigation";

// Preserve bookmarks to the retired mock network.
export default function StudyNetwork() {
  redirect("/studysync");
}
