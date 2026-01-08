{% macro generate_surrogate_key(field_list) %}
    {{ return(adapter.dispatch('generate_surrogate_key', 'analytics_warehouse')(field_list)) }}
{% endmacro %}

{% macro default__generate_surrogate_key(field_list) %}
    {#- Default implementation using dbt_utils -#}
    {{ dbt_utils.generate_surrogate_key(field_list) }}
{% endmacro %}

{% macro postgres__generate_surrogate_key(field_list) %}
    {#-
        PostgreSQL implementation of surrogate key generation
        Uses MD5 hashing of concatenated fields
    -#}
    md5(
        {% for field in field_list %}
            coalesce(cast({{ field }} as varchar), '')
            {% if not loop.last %} || '|' || {% endif %}
        {% endfor %}
    )
{% endmacro %}

{% macro bigquery__generate_surrogate_key(field_list) %}
    {#-
        BigQuery implementation of surrogate key generation
        Uses FARM_FINGERPRINT for consistent hashing
    -#}
    to_hex(farm_fingerprint(
        concat(
            {% for field in field_list %}
                coalesce(cast({{ field }} as string), '')
                {% if not loop.last %}, '|', {% endif %}
            {% endfor %}
        )
    ))
{% endmacro %}
