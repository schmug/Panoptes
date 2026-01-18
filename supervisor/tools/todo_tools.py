import json
import logging
import uuid
from pathlib import Path
from datetime import datetime, timezone
from typing import Dict, Any, List, Tuple
import aiofiles


class TodoToolHandler:
    """Handler for supervisor TODO list operations."""

    def __init__(self, session_dir: Path):
        self.session_dir = session_dir
        self.todo_file = session_dir / "supervisor_todo.json"

    def get_tool_definitions(self) -> List[Dict[str, Any]]:
        """Get OpenAI-compatible tool definitions for TODO operations."""
        return [
            {
                "type": "function",
                "function": {
                    "name": "update_supervisor_todo",
                    "description": "Add, update, or remove items from the supervisor's todo list",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "action": {
                                "type": "string",
                                "enum": [
                                    "add",
                                    "update",
                                    "remove",
                                    "complete",
                                    "add_subtask",
                                ],
                                "description": "Action to perform on todo item",
                            },
                            "item_id": {
                                "type": "string",
                                "description": "Unique ID for the todo item (required for update/remove/complete/add_subtask)",
                            },
                            "parent_id": {
                                "type": "string",
                                "description": "Parent ID for subtasks (used with add_subtask action)",
                            },
                            "description": {
                                "type": "string",
                                "description": "Description of the todo item (required for add/update)",
                            },
                            "priority": {
                                "type": "string",
                                "enum": ["high", "medium", "low"],
                                "description": "Priority level (optional, defaults to medium)",
                            },
                            "notes": {
                                "type": "string",
                                "description": "Additional notes or context (optional)",
                            },
                        },
                        "required": ["action"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "read_supervisor_todo",
                    "description": "Read the current supervisor todo list with progress tracking",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "filter_status": {
                                "type": "string",
                                "enum": ["pending", "completed", "all"],
                                "description": "Filter todos by status (default: all)",
                            },
                            "filter_priority": {
                                "type": "string",
                                "enum": ["high", "medium", "low"],
                                "description": "Filter todos by priority (optional)",
                            },
                            "item_id": {
                                "type": "string",
                                "description": "Show subtasks of specific todo item (optional)",
                            },
                            "depth": {
                                "type": "integer",
                                "description": "How many levels deep to show subtasks (default: 1 when item_id specified)",
                            },
                        },
                        "required": [],
                    },
                },
            },
        ]

    async def handle_tool_call(self, tool_name: str, arguments: Dict[str, Any]) -> str:
        """Handle a TODO tool call."""
        if tool_name == "update_supervisor_todo":
            return await self._update_supervisor_todo(arguments)
        elif tool_name == "read_supervisor_todo":
            return await self._read_supervisor_todo(arguments)
        else:
            return f"Unknown TODO tool: {tool_name}"

    async def _load_todo_list(self) -> List[Dict[str, Any]]:
        """Load the supervisor todo list from file."""
        try:
            if self.todo_file.exists():
                async with aiofiles.open(self.todo_file, "r") as f:
                    return json.loads(await f.read())
            else:
                # Initialize with empty list
                return []
        except Exception as e:
            logging.error(f"Error loading todo list: {e}")
            return []

    async def _save_todo_list(self, todos: List[Dict[str, Any]]) -> None:
        """Save the supervisor todo list to file."""
        try:
            async with aiofiles.open(self.todo_file, "w") as f:
                await f.write(json.dumps(todos, indent=2))
        except Exception as e:
            logging.error(f"Error saving todo list: {e}")

    def _find_todo_recursive(
        self, todos: List[Dict[str, Any]], item_id: str
    ) -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
        """Find a todo item recursively and return (item, parent_list)."""
        for todo in todos:
            if todo["id"] == item_id:
                return todo, todos
            if "subtasks" in todo and todo["subtasks"]:
                found_item, parent_list = self._find_todo_recursive(
                    todo["subtasks"], item_id
                )
                if found_item:
                    return found_item, parent_list
        return None, None

    def _flatten_todos_recursive(
        self, todos: List[Dict[str, Any]], depth: int = 0
    ) -> List[Tuple[Dict[str, Any], int]]:
        """Flatten hierarchical todos with depth information."""
        result = []
        for todo in todos:
            result.append((todo, depth))
            if "subtasks" in todo and todo["subtasks"]:
                result.extend(
                    self._flatten_todos_recursive(todo["subtasks"], depth + 1)
                )
        return result

    def _count_subtasks(self, todo: Dict[str, Any]) -> Tuple[int, int]:
        """Return (total_subtasks, completed_subtasks) for a todo."""
        if not todo.get("subtasks"):
            return 0, 0

        total = len(todo["subtasks"])
        completed = len([st for st in todo["subtasks"] if st["status"] == "completed"])
        return total, completed

    def _format_top_level_view(self, todos: List[Dict[str, Any]]) -> str:
        """Format the default top-level view with subtask counts."""
        result_lines = ["📝 Supervisor Todo List:", ""]

        # Summary stats
        flattened_todos = self._flatten_todos_recursive(todos)
        total_todos = len(flattened_todos)
        completed = len([t for t, _ in flattened_todos if t["status"] == "completed"])
        pending = total_todos - completed

        result_lines.append(
            f"📊 Progress: {completed}/{total_todos} completed ({pending} pending)"
        )
        result_lines.append("")

        for todo in todos:
            status_emoji = "✅" if todo["status"] == "completed" else "⏳"
            priority_emoji = {"high": "🔴", "medium": "🟡", "low": "🟢"}.get(
                todo["priority"], "⚪"
            )

            # Add subtask count info
            total_subtasks, completed_subtasks = self._count_subtasks(todo)
            subtask_info = ""
            if total_subtasks > 0:
                if completed_subtasks == total_subtasks:
                    subtask_info = f" ({total_subtasks} subtasks, all completed)"
                else:
                    subtask_info = (
                        f" ({total_subtasks} subtasks, {completed_subtasks} completed)"
                    )

            result_lines.append(
                f"{status_emoji} {priority_emoji} [{todo['id']}] {todo['description']}{subtask_info}"
            )

            if todo.get("notes"):
                result_lines.append(f"    💭 {todo['notes']}")

            created = datetime.fromisoformat(todo["created_at"].replace("Z", "+00:00"))
            result_lines.append(
                f"    📅 Created: {created.strftime('%Y-%m-%d %H:%M UTC')}"
            )

            if todo["status"] == "completed" and todo.get("completed_at"):
                completed_dt = datetime.fromisoformat(
                    todo["completed_at"].replace("Z", "+00:00")
                )
                result_lines.append(
                    f"    ✅ Completed: {completed_dt.strftime('%Y-%m-%d %H:%M UTC')}"
                )

            result_lines.append("")

        return "\n".join(result_lines)

    def _format_subtasks_view(
        self, parent_todo: Dict[str, Any], subtasks: List[Dict[str, Any]], depth: int
    ) -> str:
        """Format the subtasks drill-down view."""
        result_lines = [f"📝 Subtasks of: {parent_todo['description']}", ""]

        def add_subtasks_recursive(subtask_list, current_depth, max_depth):
            if current_depth >= max_depth:
                return

            for subtask in subtask_list:
                indent = "  " * current_depth
                tree_char = "├─ "

                status_emoji = "✅" if subtask["status"] == "completed" else "⏳"
                priority_emoji = {"high": "🔴", "medium": "🟡", "low": "🟢"}.get(
                    subtask["priority"], "⚪"
                )

                result_lines.append(
                    f"{indent}{tree_char}{status_emoji} {priority_emoji} [{subtask['id']}] {subtask['description']}"
                )

                if subtask.get("notes"):
                    result_lines.append(f"{indent}    💭 {subtask['notes']}")

                created = datetime.fromisoformat(
                    subtask["created_at"].replace("Z", "+00:00")
                )
                result_lines.append(
                    f"{indent}    📅 Created: {created.strftime('%Y-%m-%d %H:%M UTC')}"
                )

                if subtask["status"] == "completed" and subtask.get("completed_at"):
                    completed_dt = datetime.fromisoformat(
                        subtask["completed_at"].replace("Z", "+00:00")
                    )
                    result_lines.append(
                        f"{indent}    ✅ Completed: {completed_dt.strftime('%Y-%m-%d %H:%M UTC')}"
                    )

                # Recursively show deeper subtasks if within depth limit
                if subtask.get("subtasks") and current_depth + 1 < max_depth:
                    add_subtasks_recursive(
                        subtask["subtasks"], current_depth + 1, max_depth
                    )

                result_lines.append("")

        add_subtasks_recursive(subtasks, 0, depth)
        return "\n".join(result_lines)

    async def _update_supervisor_todo(self, args: Dict[str, Any]) -> str:
        """Add, update, or remove items from the supervisor's todo list."""
        action = args["action"]
        item_id = args.get("item_id")
        description = args.get("description")
        priority = args.get("priority", "medium")
        notes = args.get("notes", "")

        try:
            todos = await self._load_todo_list()

            if action == "add":
                if not description:
                    return "❌ Description is required for adding todo items"

                # Use provided item_id or generate new ID
                new_id = item_id if item_id else str(uuid.uuid4())[:8]

                new_todo = {
                    "id": new_id,
                    "description": description,
                    "priority": priority,
                    "status": "pending",
                    "notes": notes,
                    "created_at": datetime.now(timezone.utc).isoformat(),
                    "updated_at": datetime.now(timezone.utc).isoformat(),
                    "subtasks": [],
                }

                todos.append(new_todo)
                await self._save_todo_list(todos)

                logging.info(f"📝 Added todo item: {description}")
                return f"✅ Added todo item '{description}' with ID: {new_id}"

            elif action == "add_subtask":
                parent_id = args.get("parent_id")
                if not parent_id or not description:
                    return (
                        "❌ Parent ID and description are required for adding subtasks"
                    )

                # Find the parent todo item recursively
                parent_todo, parent_list = self._find_todo_recursive(todos, parent_id)
                if not parent_todo:
                    return f"❌ Parent todo item with ID '{parent_id}' not found"

                # Generate new subtask ID
                new_id = str(uuid.uuid4())[:8]

                new_subtask = {
                    "id": new_id,
                    "description": description,
                    "priority": priority,
                    "status": "pending",
                    "notes": notes,
                    "created_at": datetime.now(timezone.utc).isoformat(),
                    "updated_at": datetime.now(timezone.utc).isoformat(),
                    "subtasks": [],
                }

                # Ensure parent has subtasks array
                if "subtasks" not in parent_todo:
                    parent_todo["subtasks"] = []

                parent_todo["subtasks"].append(new_subtask)
                await self._save_todo_list(todos)

                logging.info(
                    f"📝 Added subtask: {description} to parent: {parent_todo['description']}"
                )
                return f"✅ Added subtask '{description}' with ID: {new_id} to parent '{parent_todo['description']}'"

            elif action in ["update", "remove", "complete"]:
                if not item_id:
                    return f"❌ Item ID is required for {action} action"

                # Find the todo item recursively
                todo_item, parent_list = self._find_todo_recursive(todos, item_id)
                if not todo_item:
                    return f"❌ Todo item with ID '{item_id}' not found"

                if action == "update":
                    if description:
                        todo_item["description"] = description
                    if priority:
                        todo_item["priority"] = priority
                    if notes:
                        todo_item["notes"] = notes
                    todo_item["updated_at"] = datetime.now(timezone.utc).isoformat()

                    await self._save_todo_list(todos)
                    return f"✅ Updated todo item '{todo_item['description']}'"

                elif action == "complete":
                    todo_item["status"] = "completed"
                    todo_item["completed_at"] = datetime.now(timezone.utc).isoformat()
                    todo_item["updated_at"] = datetime.now(timezone.utc).isoformat()

                    await self._save_todo_list(todos)
                    return f"✅ Completed todo item '{todo_item['description']}'"

                elif action == "remove":
                    try:
                        parent_list.remove(todo_item)
                    except ValueError:
                        return "❌ Todo item not found in parent list"
                    await self._save_todo_list(todos)
                    return f"✅ Removed todo item '{todo_item['description']}'"

            else:
                return f"❌ Unknown action: {action}"

        except Exception as e:
            return f"❌ Error managing todo list: {e}"

    async def _read_supervisor_todo(self, args: Dict[str, Any]) -> str:
        """Read the current supervisor todo list with progress tracking."""
        filter_status = args.get("filter_status", "all")
        filter_priority = args.get("filter_priority")
        item_id = args.get("item_id")
        depth = args.get("depth", 1)

        try:
            todos = await self._load_todo_list()

            if not todos:
                return "📝 No todo items yet. Use update_supervisor_todo to add items."

            # Handle drill-down view for specific item
            if item_id:
                target_todo, _ = self._find_todo_recursive(todos, item_id)
                if not target_todo:
                    return f"❌ Todo item with ID '{item_id}' not found"

                if not target_todo.get("subtasks"):
                    return (
                        f"📝 Todo item '{target_todo['description']}' has no subtasks."
                    )

                # Apply filters to subtasks
                filtered_todos = target_todo["subtasks"]
                if filter_status != "all":
                    filtered_todos = [
                        t for t in filtered_todos if t["status"] == filter_status
                    ]
                if filter_priority:
                    filtered_todos = [
                        t for t in filtered_todos if t["priority"] == filter_priority
                    ]

                if not filtered_todos:
                    filter_desc = (
                        f" (filtered by {filter_status}"
                        + (f", {filter_priority}" if filter_priority else "")
                        + ")"
                    )
                    return f"📝 No subtasks of '{target_todo['description']}' match filters{filter_desc}."

                return self._format_subtasks_view(target_todo, filtered_todos, depth)

            # Default top-level view with filters
            filtered_todos = todos
            if filter_status != "all":
                filtered_todos = [
                    t for t in filtered_todos if t["status"] == filter_status
                ]
            if filter_priority:
                filtered_todos = [
                    t for t in filtered_todos if t["priority"] == filter_priority
                ]

            if not filtered_todos:
                filter_desc = (
                    f" (filtered by {filter_status}"
                    + (f", {filter_priority}" if filter_priority else "")
                    + ")"
                )
                return f"📝 No todo items match filters{filter_desc}."

            # Sort by priority (high > medium > low) then by created date
            priority_order = {"high": 0, "medium": 1, "low": 2}
            filtered_todos.sort(
                key=lambda x: (priority_order.get(x["priority"], 1), x["created_at"])
            )

            # Return formatted top-level view
            return self._format_top_level_view(filtered_todos)

        except Exception as e:
            return f"❌ Error reading todo list: {e}"
