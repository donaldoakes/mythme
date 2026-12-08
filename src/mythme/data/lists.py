from typing import Optional
from pathlib import Path
import time
import yaml
from pydantic import TypeAdapter
from mythme.model.list import UserList
from mythme.utils.config import config
from mythme.utils.bedrock import cache_context


class ListData:
    categories = ["Documentaries", "Movies", "Novels", "TV Shows", "TV Sitcoms"]
    user_lists: list[UserList] | None = None
    context: str | None = None

    @staticmethod
    def load_user_lists() -> list[UserList]:
        before = time.time()

        dir = config.oakesville.backup_dir
        files = [f for f in Path(dir).iterdir() if f.is_file()]
        latest_file = max(files, key=lambda f: f.stat().st_mtime, default=None)
        if not latest_file:
            raise FileNotFoundError("No backup files found in the directory.")
        if not latest_file.name.startswith("backup-data_"):
            raise ValueError(
                "Latest backup file does not have the expected name format."
            )
        content = latest_file.read_text(encoding="utf-8")
        data = yaml.safe_load(content)
        user_lists_json = data["Get User Lists"]["response"]["body"]
        adapter = TypeAdapter(list[UserList])
        lists = adapter.validate_json(user_lists_json)

        # clean up data
        user_lists: list[UserList] = []
        for lst in lists:
            if lst.username == "Skip":
                user_lists.append(
                    UserList(
                        username=lst.username,
                        category=lst.category,
                        items=[it for it in lst.items if it.title and it.year],
                    )
                )
        print(
            f"Loaded oakesville user lists from: {latest_file.name} in {(time.time() - before):.2f} seconds\n"
        )

        if config.chat.recommender.context_enabled:
            print("Initializing recommender context...")
            context = "## User Ratings:\n"
            context += f"```json\n{adapter.dump_json(user_lists, indent=2).decode('utf-8')}\n```"
            ListData.context = context
            cache_context(context)

        ListData.user_lists = user_lists
        return user_lists

    @staticmethod
    def get_context() -> str:
        if not ListData.context:
            raise ValueError("Context not initialized")
        return ListData.context

    def get_user_lists(
        self, category: Optional[str] = None
    ) -> Optional[list[UserList]]:
        if category and category not in ListData.categories:
            return None
        user_lists: list[UserList] = []
        if ListData.user_lists is None:
            user_lists = ListData.load_user_lists()
        else:
            user_lists = ListData.user_lists
        if category:
            user_lists = [ul for ul in user_lists if ul.category == category]
        return user_lists

    def get_user_list(self, category: str, user: str) -> Optional[UserList]:
        user_lists = self.get_user_lists(category)
        if user_lists:
            for user_list in user_lists:
                if user_list.username == user:
                    return user_list
        return None
