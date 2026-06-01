import threading
import uuid
import time
import asyncio
from typing import Dict, Any

TASKS: Dict[str, Any] = {}


class MVPTask:
    def __init__(self, task_id, query_data):
        self.id = task_id
        self.query_data = query_data
        self.status = "Queued"
        self.log = []
        self.results = {}
        self.dossier_id = None
        self.complete = False
        self.timestamp = time.time()

    def add_log(self, message):
        self.log.append(f"{time.strftime('%H:%M:%S')} - {message}")
        self.status = message


class TaskManager:
    @staticmethod
    def start_search(engine=None, username=None, full_name=None, email=None,
                     phone=None, platforms=None, image_path=None):
        task_id = str(uuid.uuid4())
        query_data = {
            "username": username,
            "full_name": full_name,
            "email": email,
            "phone": phone,
            "platforms": platforms,
            "image_path": image_path,
        }

        task = MVPTask(task_id, query_data)
        TASKS[task_id] = task

        def run():
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)

            from core.engines.nexus_search import NexusSearchEngine
            from core.dossier_manager import create_dossier

            nexus = NexusSearchEngine()
            task.add_log("[*] Nexus Discovery Loop engaged…")

            try:
                results = loop.run_until_complete(
                    nexus.execute_discovery(query_data, status_callback=task.add_log)
                )

                task.results = results

                # Persist dossier automatically
                try:
                    task.dossier_id = create_dossier(query_data, results)
                    task.add_log(f"[NEXUS] Dossier saved → ID: {task.dossier_id}")
                except Exception as de:
                    task.add_log(f"[WARN] Dossier save failed: {de}")

                task.add_log("✅ Scan Complete.")
                task.complete = True
            except Exception as e:
                task.add_log(f"🔥 Core Error: {str(e)}")
                task.complete = True
            finally:
                loop.close()

        threading.Thread(target=run, daemon=True).start()
        return task_id

    @staticmethod
    def get_task(task_id):
        return TASKS.get(task_id)
