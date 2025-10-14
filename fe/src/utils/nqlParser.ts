interface ParsedQuery {
  action: 'select' | 'count' | 'sum' | 'avg' | 'max' | 'min' | 'group' | 'join';
  tables: string[];
  columns: string[];
  conditions: Array<{
    column: string;
    operator: string;
    value: string;
  }>;
  groupBy?: string[];
  orderBy?: {
    column: string;
    direction: 'ASC' | 'DESC';
  };
  limit?: number;
  timeRange?: {
    column: string;
    period: string;
    value: number;
  };
  aggregation?: {
    function: string;
    column: string;
    alias?: string;
  };
}

export class NQLParser {
  private static readonly TABLE_MAPPINGS: Record<string, string> = {
    'user': 'users',
    'users': 'users',
    'customer': 'customers',
    'customers': 'customers',
    'order': 'orders',
    'orders': 'orders',
    'product': 'products',
    'products': 'products',
    'sale': 'sales',
    'sales': 'sales',
    'transaction': 'transactions',
    'transactions': 'transactions',
    'employee': 'employees',
    'employees': 'employees',
    'item': 'items',
    'items': 'items',
    'invoice': 'invoices',
    'invoices': 'invoices',
    'payment': 'payments',
    'payments': 'payments',
  };

  private static readonly COLUMN_MAPPINGS: Record<string, Record<string, string>> = {
    users: {
      'name': 'name',
      'email': 'email',
      'age': 'age',
      'registration': 'created_at',
      'registered': 'created_at',
      'signup': 'created_at',
      'joined': 'created_at',
      'status': 'status',
      'active': 'is_active',
    },
    customers: {
      'name': 'name',
      'email': 'email',
      'segment': 'segment',
      'tier': 'tier',
      'registration': 'created_at',
      'registered': 'created_at',
      'location': 'location',
      'city': 'city',
      'country': 'country',
    },
    orders: {
      'total': 'total_amount',
      'amount': 'total_amount',
      'value': 'total_amount',
      'date': 'order_date',
      'created': 'created_at',
      'status': 'status',
      'customer': 'customer_id',
    },
    products: {
      'name': 'product_name',
      'price': 'price',
      'category': 'category',
      'stock': 'stock_quantity',
      'inventory': 'stock_quantity',
      'sales': 'total_sales',
      'revenue': 'revenue',
    },
    sales: {
      'amount': 'amount',
      'revenue': 'revenue',
      'date': 'sale_date',
      'product': 'product_id',
      'customer': 'customer_id',
      'quantity': 'quantity',
    }
  };

  static parse(nqlQuery: string): ParsedQuery {
    const query = nqlQuery.toLowerCase().trim();
    
    // Initialize parsed query
    const parsed: ParsedQuery = {
      action: 'select',
      tables: [],
      columns: [],
      conditions: []
    };

    // Determine action type
    if (query.includes('count') || query.includes('how many')) {
      parsed.action = 'count';
    } else if (query.includes('sum') || query.includes('total')) {
      parsed.action = 'sum';
    } else if (query.includes('average') || query.includes('avg')) {
      parsed.action = 'avg';
    } else if (query.includes('maximum') || query.includes('max') || query.includes('highest')) {
      parsed.action = 'max';
    } else if (query.includes('minimum') || query.includes('min') || query.includes('lowest')) {
      parsed.action = 'min';
    } else if (query.includes('group by') || query.includes('by segment') || query.includes('by category')) {
      parsed.action = 'group';
    }

    // Extract tables
    for (const [key, table] of Object.entries(this.TABLE_MAPPINGS)) {
      if (query.includes(key)) {
        if (!parsed.tables.includes(table)) {
          parsed.tables.push(table);
        }
      }
    }

    // Default to users table if no table found
    if (parsed.tables.length === 0) {
      parsed.tables.push('users');
    }

    // Extract time conditions
    const timePatterns = [
      { pattern: /last (\d+) days?/, column: 'created_at', operator: '>=', valueFunc: (n: number) => `NOW() - INTERVAL ${n} DAY` },
      { pattern: /past (\d+) days?/, column: 'created_at', operator: '>=', valueFunc: (n: number) => `NOW() - INTERVAL ${n} DAY` },
      { pattern: /last (\d+) weeks?/, column: 'created_at', operator: '>=', valueFunc: (n: number) => `NOW() - INTERVAL ${n} WEEK` },
      { pattern: /last (\d+) months?/, column: 'created_at', operator: '>=', valueFunc: (n: number) => `NOW() - INTERVAL ${n} MONTH` },
      { pattern: /this year/, column: 'created_at', operator: '>=', valueFunc: () => `DATE_FORMAT(NOW(), '%Y-01-01')` },
      { pattern: /this month/, column: 'created_at', operator: '>=', valueFunc: () => `DATE_FORMAT(NOW(), '%Y-%m-01')` },
    ];

    for (const timePattern of timePatterns) {
      const match = query.match(timePattern.pattern);
      if (match) {
        const value = match[1] ? parseInt(match[1]) : 0;
        parsed.conditions.push({
          column: timePattern.column,
          operator: timePattern.operator,
          value: timePattern.valueFunc(value)
        });
        break;
      }
    }

    // Extract status conditions
    if (query.includes('active')) {
      parsed.conditions.push({
        column: 'status',
        operator: '=',
        value: "'active'"
      });
    }

    // Extract ordering
    if (query.includes('top') || query.includes('highest') || query.includes('most')) {
      const limitMatch = query.match(/top (\d+)/);
      if (limitMatch) {
        parsed.limit = parseInt(limitMatch[1]);
      }
      parsed.orderBy = { column: 'created_at', direction: 'DESC' };
    }

    // Extract specific column references for ordering
    if (query.includes('revenue') || query.includes('sales')) {
      parsed.orderBy = { column: 'revenue', direction: 'DESC' };
    } else if (query.includes('date')) {
      parsed.orderBy = { column: 'created_at', direction: 'DESC' };
    }

    // Extract grouping
    if (query.includes('by segment')) {
      parsed.groupBy = ['segment'];
    } else if (query.includes('by category')) {
      parsed.groupBy = ['category'];
    } else if (query.includes('by customer')) {
      parsed.groupBy = ['customer_id'];
    }

    return parsed;
  }

  static generateSQL(parsed: ParsedQuery): string {
    let sql = '';
    const mainTable = parsed.tables[0];

    // SELECT clause
    switch (parsed.action) {
      case 'count':
        sql = 'SELECT COUNT(*) as total_count';
        break;
      case 'sum':
        sql = 'SELECT SUM(total_amount) as total_sum';
        break;
      case 'avg':
        sql = 'SELECT AVG(total_amount) as average_value';
        break;
      case 'max':
        sql = 'SELECT MAX(total_amount) as maximum_value';
        break;
      case 'min':
        sql = 'SELECT MIN(total_amount) as minimum_value';
        break;
      case 'group':
        if (parsed.groupBy) {
          sql = `SELECT ${parsed.groupBy.join(', ')}, COUNT(*) as count`;
        } else {
          sql = 'SELECT *';
        }
        break;
      default:
        sql = 'SELECT *';
    }

    // FROM clause
    sql += `\nFROM ${mainTable}`;

    // JOIN clauses (if multiple tables)
    if (parsed.tables.length > 1) {
      for (let i = 1; i < parsed.tables.length; i++) {
        const joinTable = parsed.tables[i];
        sql += `\nJOIN ${joinTable} ON ${mainTable}.${joinTable.slice(0, -1)}_id = ${joinTable}.id`;
      }
    }

    // WHERE clause
    if (parsed.conditions.length > 0) {
      sql += '\nWHERE ';
      const conditions = parsed.conditions.map(cond => {
        return `${cond.column} ${cond.operator} ${cond.value}`;
      });
      sql += conditions.join(' AND ');
    }

    // GROUP BY clause
    if (parsed.groupBy) {
      sql += `\nGROUP BY ${parsed.groupBy.join(', ')}`;
    }

    // ORDER BY clause
    if (parsed.orderBy) {
      sql += `\nORDER BY ${parsed.orderBy.column} ${parsed.orderBy.direction}`;
    }

    // LIMIT clause
    if (parsed.limit) {
      sql += `\nLIMIT ${parsed.limit}`;
    }

    sql += ';';
    return sql;
  }

  static convertNQLToSQL(nqlQuery: string): string {
    try {
      const parsed = this.parse(nqlQuery);
      return this.generateSQL(parsed);
    } catch (error) {
      console.error('Error parsing NQL query:', error);
      return `-- Error: Could not parse the natural language query
-- Please try rephrasing your request

SELECT *
FROM table_name
WHERE condition = 'value'
ORDER BY created_at DESC;`;
    }
  }
}