# Dashboard Charts Documentation

## Overview

The admin dashboard features two real-time charts that provide valuable business insights:

1. **Sales Overview (Last 7 Days)** - A line chart showing daily sales totals
2. **Top Selling Products** - A bar chart showing the 5 best-selling products

Both charts are implemented using Chart.js and are automatically updated with real data from the database. These charts are a key feature of the admin panel, providing at-a-glance information about business performance.

## Implementation Details

### Files Involved

1. **Template File**: `admin_panel/templates/admin_panel/dashboard.html`
   - Contains the HTML structure and JavaScript for the charts
   - Uses Django template variables to pass data from the backend

2. **View File**: `admin_panel/views.py`
   - Contains the `dashboard` view function that prepares the data for the charts
   - Queries the database to get sales data and top products

3. **Models**: 
   - `app1/models.py` - Contains the `Order` and `OrderItem` models used for chart data

### Sales Overview Chart

#### Data Source

The Sales Overview chart displays the total sales amount for each of the last 7 days. The data is retrieved in the `dashboard` view function:

```python
# Sales data for chart - last 7 days
today = datetime.now().date()
last_week = today - timedelta(days=7)

daily_sales = Order.objects.filter(
    created_at__gte=last_week
).extra(
    select={'day': 'date(created_at)'}
).values('day').annotate(
    total=Sum('total_amount')
).order_by('day')
```

This query:
1. Filters orders from the last 7 days
2. Groups them by day
3. Calculates the total amount for each day
4. Orders the results by day

#### Chart Rendering

In the template, the chart is rendered using Chart.js with the data passed from the view:

```javascript
// Sales Chart - Real-time data
var ctx = document.getElementById('salesChart').getContext('2d');
var salesChart = new Chart(ctx, {
    type: 'line',
    data: {
        labels: [
            {% for sale in daily_sales %}
                '{{ sale.day|date:"M d" }}',
            {% endfor %}
        ],
        datasets: [{
            label: 'Sales',
            data: [
                {% for sale in daily_sales %}
                    {{ sale.total|floatformat:0 }},
                {% endfor %}
            ],
            backgroundColor: 'rgba(0, 123, 255, 0.2)',
            borderColor: 'rgba(0, 123, 255, 1)',
            borderWidth: 1
        }]
    },
    options: {
        scales: {
            y: {
                beginAtZero: true
            }
        }
    }
});
```

The Django template engine processes the `for` loops to generate the labels and data arrays with the actual values from the database.

### Top Selling Products Chart

#### Data Source

The Top Selling Products chart displays the 5 best-selling products by quantity. The data is retrieved in the `dashboard` view function:

```python
# Top selling products data
top_products = OrderItem.objects.values(
    'product__title'
).annotate(
    total_quantity=Sum('quantity')
).order_by('-total_quantity')[:5]
```

This query:
1. Groups order items by product title
2. Calculates the total quantity sold for each product
3. Orders the results by total quantity (descending)
4. Limits the results to the top 5 products

#### Chart Rendering

In the template, the chart is rendered using Chart.js with the data passed from the view:

```javascript
// Products Chart - Real-time data
var ctx2 = document.getElementById('productsChart').getContext('2d');
var productsChart = new Chart(ctx2, {
    type: 'bar',
    data: {
        labels: [
            {% for product in top_products %}
                '{{ product.product__title }}',
            {% endfor %}
        ],
        datasets: [{
            label: 'Units Sold',
            data: [
                {% for product in top_products %}
                    {{ product.total_quantity }},
                {% endfor %}
            ],
            backgroundColor: [
                'rgba(255, 99, 132, 0.2)',
                'rgba(54, 162, 235, 0.2)',
                'rgba(255, 206, 86, 0.2)',
                'rgba(75, 192, 192, 0.2)',
                'rgba(153, 102, 255, 0.2)'
            ],
            borderColor: [
                'rgba(255, 99, 132, 1)',
                'rgba(54, 162, 235, 1)',
                'rgba(255, 206, 86, 1)',
                'rgba(75, 192, 192, 1)',
                'rgba(153, 102, 255, 1)'
            ],
            borderWidth: 1
        }]
    },
    options: {
        scales: {
            y: {
                beginAtZero: true
            }
        }
    }
});
```

Again, the Django template engine processes the `for` loops to generate the labels and data arrays with the actual values from the database.

## How the Charts Update

The charts are updated whenever the dashboard page is loaded or refreshed. The data is queried from the database in real-time, so any new orders or changes to existing orders will be reflected in the charts immediately upon page refresh.

For a more dynamic experience, you could implement automatic refreshing using JavaScript's `setInterval` function or WebSockets for real-time updates without requiring a page refresh.

## Customizing the Charts

### Changing the Time Period

To change the time period for the Sales Overview chart (e.g., to show the last 30 days instead of 7), modify the `dashboard` view function in `admin_panel/views.py`:

```python
# Change this line
last_week = today - timedelta(days=7)

# To this
last_month = today - timedelta(days=30)

# And update the filter
daily_sales = Order.objects.filter(
    created_at__gte=last_month
)...
```

### Changing the Number of Products

To change the number of products shown in the Top Selling Products chart, modify the slice at the end of the query in the `dashboard` view function:

```python
# Change this line
top_products = OrderItem.objects.values(...).order_by('-total_quantity')[:5]

# To this (for example, to show top 10)
top_products = OrderItem.objects.values(...).order_by('-total_quantity')[:10]
```

### Changing Chart Colors

To change the colors of the charts, modify the `backgroundColor` and `borderColor` arrays in the JavaScript code in `dashboard.html`.

## Troubleshooting

### No Data Showing

If no data is showing in the charts:

1. Check if there are any orders in the database
2. Check if the orders have dates within the last 7 days
3. Check the browser console for JavaScript errors
4. Add debug print statements in the view function to verify the queries are returning data

### Chart Not Rendering

If the chart container is visible but the chart is not rendering:

1. Check if Chart.js is properly loaded
2. Check the browser console for JavaScript errors
3. Verify that the canvas elements have the correct IDs (`salesChart` and `productsChart`)

## Future Enhancements

1. **Real-time Updates** - Implement WebSockets to update the charts in real-time without page refresh
2. **Interactive Charts** - Add tooltips, zooming, and other interactive features
3. **Filtering Options** - Allow users to select different time periods or product categories
4. **Export Options** - Add buttons to export chart data as CSV or the chart itself as an image
5. **More Charts** - Add additional charts for other metrics like customer demographics, payment methods, etc.