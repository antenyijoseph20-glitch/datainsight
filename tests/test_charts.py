
import matplotlib.pyplot as plt
import pandas as pd
import pytest

from datainsight.visualization.charts import (
    create_histogram,
    create_bar_chart,
    create_box_plot,
    create_scatter_plot,
    create_correlation_heatmap,
)


@pytest.fixture
def sample_dataframe():
    return pd.DataFrame({
        "product": ["Laptop", "Mouse", "Keyboard", "Monitor"],
        "region": ["North", "South", "North", "West"],
        "quantity": [2, 5, 3, 4],
        "unit_price": [1000, 200, 500, 800],
        "revenue": [1800, 1000, 1425, 3200],
    })


def test_create_histogram(sample_dataframe):
    figure = create_histogram(
        sample_dataframe,
        "quantity",
    )

    assert isinstance(figure, plt.Figure)
    assert len(figure.axes) == 1

    plt.close(figure)


def test_histogram_rejects_non_numeric_column(sample_dataframe):
    with pytest.raises(ValueError):
        create_histogram(sample_dataframe, "product")


def test_histogram_rejects_unknown_column(sample_dataframe):
    with pytest.raises(ValueError):
        create_histogram(sample_dataframe, "unknown")


def test_histogram_rejects_invalid_bins(sample_dataframe):
    with pytest.raises(ValueError):
        create_histogram(
            sample_dataframe,
            "quantity",
            bins=0,
        )


def test_create_bar_chart(sample_dataframe):
    figure = create_bar_chart(
        sample_dataframe,
        category_column="product",
        value_column="revenue",
    )

    assert isinstance(figure, plt.Figure)
    assert len(figure.axes) == 1

    plt.close(figure)


def test_bar_chart_supports_mean_aggregation(sample_dataframe):
    figure = create_bar_chart(
        sample_dataframe,
        category_column="region",
        value_column="revenue",
        aggregation="mean",
    )

    assert isinstance(figure, plt.Figure)

    plt.close(figure)


def test_bar_chart_supports_count_aggregation(sample_dataframe):
    figure = create_bar_chart(
        sample_dataframe,
        category_column="region",
        value_column="revenue",
        aggregation="count",
    )

    assert isinstance(figure, plt.Figure)

    plt.close(figure)


def test_bar_chart_rejects_invalid_aggregation(sample_dataframe):
    with pytest.raises(ValueError):
        create_bar_chart(
            sample_dataframe,
            "product",
            "revenue",
            aggregation="median",
        )


def test_bar_chart_rejects_invalid_top_n(sample_dataframe):
    with pytest.raises(ValueError):
        create_bar_chart(
            sample_dataframe,
            "product",
            "revenue",
            top_n=0,
        )


def test_create_box_plot(sample_dataframe):
    figure = create_box_plot(
        sample_dataframe,
        "revenue",
    )

    assert isinstance(figure, plt.Figure)

    plt.close(figure)


def test_box_plot_supports_category(sample_dataframe):
    figure = create_box_plot(
        sample_dataframe,
        "revenue",
        category_column="region",
    )

    assert isinstance(figure, plt.Figure)

    plt.close(figure)


def test_box_plot_rejects_non_numeric_column(sample_dataframe):
    with pytest.raises(ValueError):
        create_box_plot(
            sample_dataframe,
            "product",
        )


def test_create_scatter_plot(sample_dataframe):
    figure = create_scatter_plot(
        sample_dataframe,
        "quantity",
        "revenue",
    )

    assert isinstance(figure, plt.Figure)

    plt.close(figure)


def test_scatter_plot_rejects_non_numeric_column(sample_dataframe):
    with pytest.raises(ValueError):
        create_scatter_plot(
            sample_dataframe,
            "product",
            "revenue",
        )


def test_create_correlation_heatmap(sample_dataframe):
    figure = create_correlation_heatmap(sample_dataframe)

    assert isinstance(figure, plt.Figure)

    plt.close(figure)


def test_heatmap_rejects_insufficient_numeric_columns():
    dataframe = pd.DataFrame({
        "quantity": [2, 3, 4],
        "product": ["A", "B", "C"],
    })

    with pytest.raises(ValueError):
        create_correlation_heatmap(dataframe)


def test_heatmap_rejects_invalid_method(sample_dataframe):
    with pytest.raises(ValueError):
        create_correlation_heatmap(
            sample_dataframe,
            method="invalid",
        )


def test_chart_functions_reject_empty_dataset():
    dataframe = pd.DataFrame()

    with pytest.raises(ValueError):
        create_histogram(dataframe, "quantity")


def test_chart_functions_reject_non_dataframe():
    with pytest.raises(TypeError):
        create_histogram(
            ["not", "a", "dataframe"],
            "quantity",
        )
