from bancada_rtc.application.history_service import HistoryService


def test_history_service_lists_only_completed_records(
    history_repository, scenario, simulation
) -> None:
    history_repository.save_completed(scenario, simulation)

    service = HistoryService(history_repository)

    assert service.list_simulations() == [simulation]
    assert service.get_simulation(simulation.id) == simulation
    assert service.get_scenario(scenario.id) == scenario
