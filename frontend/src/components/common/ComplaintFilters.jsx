import { Search } from 'lucide-react';
import { STATUS_LIST } from '../../utils/formatters';

export default function ComplaintFilters({
  statusFilter,
  onStatusChange,
  searchQuery,
  onSearchChange,
  searchPlaceholder = 'Search ID, department, or issue...',
}) {
  return (
    <div className="filter-toolbar">
      <div className="status-pills">
        {['All', ...STATUS_LIST].map((st) => (
          <button
            key={st}
            type="button"
            className={`filter-pill ${statusFilter === st ? 'is-active' : ''}`}
            onClick={() => onStatusChange(st)}
          >
            {st}
          </button>
        ))}
      </div>
      <div className="search-box">
        <Search size={15} />
        <input
          type="text"
          placeholder={searchPlaceholder}
          value={searchQuery}
          onChange={(e) => onSearchChange(e.target.value)}
        />
      </div>
    </div>
  );
}
