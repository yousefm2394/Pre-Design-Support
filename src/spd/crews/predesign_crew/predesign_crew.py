from crewai import Agent, Crew, Process, Task
from crewai.project import CrewBase, agent, crew, task

from spd.tools.system_selector import select_structural_system
from spd.tools.member_sizing import size_members
from spd.tools.quantity_takeoff import estimate_material_quantities
from spd.tools.cost_estimator import estimate_cost
from spd.tools.ifc_builder import build_ifc_model
from spd.tools.report_compiler import compile_report


@CrewBase
class PredesignCrew:
    """Pre-design structural decision support crew (system selection, sizing,
    quantities, cost, schedule, decision/report, IFC model)."""

    agents_config = "config/agents.yaml"
    tasks_config = "config/tasks.yaml"

    # ---- agents ----

    @agent
    def systems_manager(self) -> Agent:
        return Agent(config=self.agents_config["systems_manager"], tools=[select_structural_system], verbose=True)

    @agent
    def sizing_manager(self) -> Agent:
        return Agent(config=self.agents_config["sizing_manager"], tools=[size_members], verbose=True)

    @agent
    def quantities_manager(self) -> Agent:
        return Agent(config=self.agents_config["quantities_manager"], tools=[estimate_material_quantities], verbose=True)

    @agent
    def cost_manager(self) -> Agent:
        return Agent(config=self.agents_config["cost_manager"], tools=[estimate_cost], verbose=True)

    @agent
    def schedule_manager(self) -> Agent:
        return Agent(config=self.agents_config["schedule_manager"], verbose=True)

    @agent
    def decision_manager(self) -> Agent:
        return Agent(config=self.agents_config["decision_manager"], tools=[compile_report], verbose=True)

    @agent
    def bim_manager(self) -> Agent:
        return Agent(config=self.agents_config["bim_manager"], tools=[build_ifc_model], verbose=True)

    # ---- tasks ----

    @task
    def select_system_task(self) -> Task:
        return Task(config=self.tasks_config["select_system_task"])

    @task
    def size_members_task(self) -> Task:
        return Task(config=self.tasks_config["size_members_task"], context=[self.select_system_task()])

    @task
    def estimate_quantities_task(self) -> Task:
        return Task(config=self.tasks_config["estimate_quantities_task"])

    @task
    def estimate_cost_task(self) -> Task:
        return Task(config=self.tasks_config["estimate_cost_task"], context=[self.estimate_quantities_task()])

    @task
    def estimate_schedule_task(self) -> Task:
        return Task(config=self.tasks_config["estimate_schedule_task"])

    @task
    def build_ifc_task(self) -> Task:
        return Task(config=self.tasks_config["build_ifc_task"])

    @task
    def decision_task(self) -> Task:
        return Task(config=self.tasks_config["decision_task"])

    @task
    def compile_report_task(self) -> Task:
        return Task(config=self.tasks_config["compile_report_task"], context=[self.decision_task()])

    # ---- crews ----

    # 1) core: system selection -> member sizing (sizing depends on the chosen system)
    @crew
    def core_crew(self) -> Crew:
        return Crew(
            agents=[self.systems_manager(), self.sizing_manager()],
            tasks=[self.select_system_task(), self.size_members_task()],
            process=Process.sequential,
            verbose=True,
        )

    # 2) quantities -> cost (cost depends on quantities); can run in parallel with #3, #4
    @crew
    def quantities_cost_crew(self) -> Crew:
        return Crew(
            agents=[self.quantities_manager(), self.cost_manager()],
            tasks=[self.estimate_quantities_task(), self.estimate_cost_task()],
            process=Process.sequential,
            verbose=True,
        )

    # 3) schedule: only depends on sizing; can run in parallel with #2, #4
    @crew
    def schedule_crew(self) -> Crew:
        return Crew(
            agents=[self.schedule_manager()],
            tasks=[self.estimate_schedule_task()],
            process=Process.sequential,
            verbose=True,
        )

    # 4) IFC build: only depends on sizing; can run in parallel with #2, #3
    @crew
    def ifc_crew(self) -> Crew:
        return Crew(
            agents=[self.bim_manager()],
            tasks=[self.build_ifc_task()],
            process=Process.sequential,
            verbose=True,
        )

    # 5) decision + report compile: depends on quantities, cost, schedule (and sizing/system)
    @crew
    def decision_crew(self) -> Crew:
        return Crew(
            agents=[self.decision_manager()],
            tasks=[self.decision_task(), self.compile_report_task()],
            process=Process.sequential,
            verbose=True,
        )
