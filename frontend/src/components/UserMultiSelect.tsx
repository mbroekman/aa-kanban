import { X } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import type { UserRef } from "@/types";

interface UserMultiSelectProps {
  users: UserRef[];
  selectedIds: number[];
  onChange: (ids: number[]) => void;
  disabled?: boolean;
  /** Users that are selected but not in `users` (e.g. no longer eligible). */
  fallbackUsers?: UserRef[];
  placeholder?: string;
  emptyText?: string;
}

const userLabel = (u: UserRef) => u.display_name || u.username;

/**
 * Selected users as removable chips plus a dropdown to add more. Used for card
 * assignees and team/group membership.
 */
export function UserMultiSelect({
  users,
  selectedIds,
  onChange,
  disabled = false,
  fallbackUsers = [],
  placeholder = "+ Add user...",
  emptyText = "None",
}: UserMultiSelectProps) {
  const selected = selectedIds
    .map(
      (id) =>
        users.find((u) => u.id === id) || fallbackUsers.find((u) => u.id === id)
    )
    .filter((u): u is UserRef => Boolean(u));
  const options = users
    .filter((u) => !selectedIds.includes(u.id))
    .sort((a, b) => userLabel(a).localeCompare(userLabel(b)));

  return (
    <div>
      {selected.length > 0 && (
        <div className="flex flex-wrap gap-1.5 mb-2">
          {selected.map((u) => (
            <Badge
              key={u.id}
              variant="default"
              className="text-[11px] flex items-center gap-1 pr-1"
            >
              <span>{userLabel(u)}</span>
              {!disabled && (
                <button
                  type="button"
                  onClick={() => onChange(selectedIds.filter((id) => id !== u.id))}
                  title={`Remove ${userLabel(u)}`}
                  className="rounded-full p-0.5 hover:bg-black/20 cursor-pointer bg-transparent border-0 text-current"
                >
                  <X className="h-3 w-3" />
                </button>
              )}
            </Badge>
          ))}
        </div>
      )}
      {!disabled ? (
        <select
          value=""
          onChange={(e) => {
            const uid = Number(e.target.value);
            if (uid && !selectedIds.includes(uid)) {
              onChange([...selectedIds, uid]);
            }
          }}
          className="flex h-9 w-full rounded-md border border-input bg-background/80 px-2.5 text-xs text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
        >
          <option value="">{placeholder}</option>
          {options.map((u) => (
            <option key={u.id} value={u.id}>
              {userLabel(u)}
            </option>
          ))}
        </select>
      ) : selected.length === 0 ? (
        <p className="text-xs text-muted-foreground italic m-0">{emptyText}</p>
      ) : null}
    </div>
  );
}
